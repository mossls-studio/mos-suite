// SPDX-License-Identifier: Apache-2.0
// Copyright (C) 2026 MOSSLS

// InstallerCore.cs — payload extraction, install/uninstall, retired cleanup,
// optional Depth Anything V2 Small online download with SHA-256 verification.
// Kept C# 5 compatible for Windows inbox .NET Framework csc.exe.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;

namespace MosSuite
{
    internal sealed class ComponentInfo
    {
        public string Id;
        public string Wasm;
        public string HelperExe;
        public string LegacyWasm;
        public string CompanionScript;
        public string Version;
        public string Group;
        public bool CustomUi;
        public bool AiDepth;
        public bool Selected = true;

        public bool IsHelper { get { return !string.IsNullOrEmpty(HelperExe); } }

        public string Name(string namesLang)
        {
            return L10n.EffectName(Id, namesLang);
        }
    }

    internal sealed class InstallOptions
    {
        public string Root;
        public string NamesLanguage = "system";   // "system" | "en"
        public string ParamsLanguage = "system";  // "system" | "zh" | "en"
        public bool DownloadDepthModel = false;
        public string ModelMirror = "auto";       // "auto" | "hf" | "mirror"
        public List<ComponentInfo> Components = new List<ComponentInfo>();
    }

    internal sealed class InstallReport
    {
        public bool Ok;
        public string Error;
        public string Root;
        public int InstalledCount;
        public bool InstalledAnyHelper;
        public bool InstalledAnyAiDepth;
        public string ModelStatus = "skipped"; // "skipped" | "present" | "downloaded" | "failed"
        public string ModelError = "";
    }

    internal sealed class InstallState
    {
        public bool Installed;
        public string SuiteVersion = "";
        public string NamesLanguage = "system";
        public string ParamsLanguage = "system";
        public string Root = "";
        public List<string> Files = new List<string>();

        public bool Has(ComponentInfo c)
        {
            if (Files.Exists(delegate(string f) { return f.IndexOf(c.Id, StringComparison.OrdinalIgnoreCase) >= 0; }))
                return true;
            if (Root.Length == 0) return false;
            if (c.IsHelper)
                return File.Exists(Path.Combine(Root, "helpers", c.HelperExe));
            return !string.IsNullOrEmpty(c.Wasm) && File.Exists(Path.Combine(Root, "Plug-ins", c.Wasm));
        }
    }

    internal static class InstallerCore
    {
        public const string SuiteVersion = "2.0.0";
        public const string ConfigName = "mos-suite.json";
        public const string RecordDir = "mos-suite";
        public const string StartupScript = "mos-load-helpers.jsx";
        public const string LooksEditorScript = "mos_looks_editor.jsx";
        public const string DepthWorkerScript = "mos_depth_worker.py";
        public const string DepthModelFile = "depth_anything_v2_small.onnx";
        public const long DepthModelSize = 99060839L;
        public const string DepthModelSha256 = "afb6a5c28f3b6bf1618c6e43f02073ef9dfdc70e937502d51603e57b0a1df10c";
        public const string DepthModelUrlHf = "https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx";
        public const string DepthModelUrlMirror = "https://hf-mirror.com/onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx";

        public static readonly string[] RetiredHelpers = {
            "effectcraft-helper-mos-opticalflares.exe"
        };

        public static readonly string[] AllHelperProcessNames = {
            "effectcraft-helper-mos-dissolve",
            "effectcraft-helper-mos-mir",
            "effectcraft-helper-mos-particular",
            "effectcraft-helper-mos-deband",
            "effectcraft-helper-mos-deflicker",
            "effectcraft-helper-mos-deepglow",
            "effectcraft-helper-mos-lightfactory",
            "effectcraft-helper-mos-lightsweep",
            "effectcraft-helper-mos-shine",
            "effectcraft-helper-mos-rain",
            "effectcraft-helper-mos-lens",
            "effectcraft-helper-mos-linearwipe",
            "effectcraft-helper-mos-wipecircle",
            "effectcraft-helper-mos-warpchroma",
            "effectcraft-helper-mos-bokeh",
            "effectcraft-helper-mos-dirblur",
            "effectcraft-helper-mos-radialblur",
            "effectcraft-helper-mos-zblur",
            "effectcraft-helper-mos-lightmix",
            "effectcraft-helper-mos-rimlight",
            "effectcraft-helper-mos-shadowstudio",
            "effectcraft-helper-mos-normalmap",
            "effectcraft-helper-mos-relight",
            "effectcraft-helper-mos-colorista",
            "effectcraft-helper-mos-looks",
            "effectcraft-helper-mos-vibrance",
            "effectcraft-helper-mos-halftone",
            "effectcraft-helper-mos-pixelsort",
            "effectcraft-helper-mos-posterize",
            "effectcraft-helper-mos-psykoblobs",
            "effectcraft-helper-mos-scanlines",
            "effectcraft-helper-mos-texturecells",
            "effectcraft-helper-mos-twitch",
            "effectcraft-helper-mos-vignette",
            // Retired helper kept here so upgrade stops it cleanly
            "effectcraft-helper-mos-opticalflares"
        };

        public static string DefaultRoot()
        {
            return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "EffectCraft");
        }

        public static List<ComponentInfo> Components()
        {
            List<ComponentInfo> list = new List<ComponentInfo>();
            // MOS 3D (3)
            list.Add(Helper("dissolve",     "3d",      "effectcraft-helper-mos-dissolve.exe",     "",              "1.0.0", false, false, ""));
            list.Add(Helper("mir",          "3d",      "effectcraft-helper-mos-mir.exe",          "",              "1.0.0", false, false, ""));
            list.Add(Helper("particular",   "3d",      "effectcraft-helper-mos-particular.exe",   "",              "1.0.0", true,  false, ""));
            // MOS Repair (2)
            list.Add(Helper("deband",       "repair",  "effectcraft-helper-mos-deband.exe",       "",              "1.0.0", false, false, ""));
            list.Add(Helper("deflicker",    "repair",  "effectcraft-helper-mos-deflicker.exe",    "",              "1.0.0", false, false, ""));
            // MOS Light (4)
            list.Add(Helper("deepglow",     "light",   "effectcraft-helper-mos-deepglow.exe",     "",              "1.0.0", false, false, ""));
            list.Add(Helper("lightfactory", "light",   "effectcraft-helper-mos-lightfactory.exe", "",              "1.1.0", false, false, ""));
            list.Add(Helper("lightsweep",   "light",   "effectcraft-helper-mos-lightsweep.exe",   "",              "1.2.0", false, false, ""));
            list.Add(Helper("shine",        "light",   "effectcraft-helper-mos-shine.exe",        "",              "1.0.0", false, false, ""));
            // MOS Deform (8)
            list.Add(Wasm("shake",          "deform",  "mos_shake.wasm",                          "",              "1.2.0"));
            list.Add(Wasm("shrink",         "deform",  "ae_warp.wasm",                            "mos_shrink.wasm","1.3.0"));
            list.Add(Wasm("ripple",         "deform",  "mos_ripple.wasm",                         "",              "1.1.0"));
            list.Add(Helper("rain",         "deform",  "effectcraft-helper-mos-rain.exe",         "mos_rain.wasm", "5.0.0", false, false, ""));
            list.Add(Helper("lens",         "deform",  "effectcraft-helper-mos-lens.exe",         "mos_lens.wasm", "2.0.0", false, false, ""));
            list.Add(Helper("linearwipe",   "deform",  "effectcraft-helper-mos-linearwipe.exe",   "",              "1.0.0", false, false, ""));
            list.Add(Helper("wipecircle",   "deform",  "effectcraft-helper-mos-wipecircle.exe",   "",              "1.0.0", false, false, ""));
            list.Add(Helper("warpchroma",   "deform",  "effectcraft-helper-mos-warpchroma.exe",   "",              "1.0.0", false, false, ""));
            // MOS Blur (5)
            list.Add(Wasm("blur",           "blur",    "mos_blur.wasm",                           "",              "0.1.0"));
            list.Add(Helper("bokeh",        "blur",    "effectcraft-helper-mos-bokeh.exe",        "",              "1.0.0", false, false, ""));
            list.Add(Helper("dirblur",      "blur",    "effectcraft-helper-mos-dirblur.exe",      "",              "1.0.0", false, false, ""));
            list.Add(Helper("radialblur",   "blur",    "effectcraft-helper-mos-radialblur.exe",   "",              "1.0.0", false, false, ""));
            list.Add(Helper("zblur",        "blur",    "effectcraft-helper-mos-zblur.exe",        "",              "1.0.0", false, true,  ""));
            // MOS VFX (6)
            list.Add(Wasm("shadow",         "vfx",     "mos_shadow.wasm",                         "",              "0.6.2"));
            list.Add(Helper("lightmix",     "vfx",     "effectcraft-helper-mos-lightmix.exe",     "",              "1.5.0", false, false, ""));
            list.Add(Helper("rimlight",     "vfx",     "effectcraft-helper-mos-rimlight.exe",     "",              "1.0.0", false, false, ""));
            list.Add(Helper("shadowstudio", "vfx",     "effectcraft-helper-mos-shadowstudio.exe", "",              "1.0.0", false, false, ""));
            list.Add(Helper("normalmap",    "vfx",     "effectcraft-helper-mos-normalmap.exe",    "",              "1.0.0", false, false, ""));
            list.Add(Helper("relight",      "vfx",     "effectcraft-helper-mos-relight.exe",      "",              "1.1.0", false, true,  ""));
            // MOS Color (3)
            list.Add(Helper("colorista",    "color",   "effectcraft-helper-mos-colorista.exe",    "",              "1.0.0", true,  false, ""));
            list.Add(Helper("looks",        "color",   "effectcraft-helper-mos-looks.exe",        "",              "1.0.0", true,  false, LooksEditorScript));
            list.Add(Helper("vibrance",     "color",   "effectcraft-helper-mos-vibrance.exe",     "",              "1.0.0", false, false, ""));
            // MOS Stylize (8)
            list.Add(Helper("halftone",     "stylize", "effectcraft-helper-mos-halftone.exe",     "",              "1.0.0", false, false, ""));
            list.Add(Helper("pixelsort",    "stylize", "effectcraft-helper-mos-pixelsort.exe",    "",              "1.0.0", false, false, ""));
            list.Add(Helper("posterize",    "stylize", "effectcraft-helper-mos-posterize.exe",    "",              "1.0.0", false, false, ""));
            list.Add(Helper("psykoblobs",   "stylize", "effectcraft-helper-mos-psykoblobs.exe",   "",              "1.0.0", false, false, ""));
            list.Add(Helper("scanlines",    "stylize", "effectcraft-helper-mos-scanlines.exe",    "",              "1.0.0", false, false, ""));
            list.Add(Helper("texturecells", "stylize", "effectcraft-helper-mos-texturecells.exe", "",              "1.0.0", false, false, ""));
            list.Add(Helper("twitch",       "stylize", "effectcraft-helper-mos-twitch.exe",       "",              "1.0.0", false, false, ""));
            list.Add(Helper("vignette",     "stylize", "effectcraft-helper-mos-vignette.exe",     "",              "1.0.0", false, false, ""));
            return list;
        }

        private static ComponentInfo Wasm(string id, string group, string wasm, string legacy, string ver)
        {
            return new ComponentInfo { Id = id, Group = group, Wasm = wasm, HelperExe = "", LegacyWasm = legacy, CompanionScript = "", Version = ver };
        }

        private static ComponentInfo Helper(string id, string group, string exe, string legacy, string ver, bool customUi, bool aiDepth, string companion)
        {
            return new ComponentInfo { Id = id, Group = group, Wasm = "", HelperExe = exe, LegacyWasm = legacy, CompanionScript = companion, Version = ver, CustomUi = customUi, AiDepth = aiDepth };
        }

        public static string Variant(string namesLang, string paramsLang)
        {
            return namesLang + "-" + paramsLang;
        }

        public static bool HasAnyHelper(InstallOptions o)
        {
            foreach (ComponentInfo c in o.Components)
            {
                if (c.Selected && c.IsHelper) return true;
            }
            return false;
        }

        public static bool HasAnyAiDepth(InstallOptions o)
        {
            foreach (ComponentInfo c in o.Components)
            {
                if (c.Selected && c.AiDepth) return true;
            }
            return false;
        }

        public static bool IsDepthModelValid(string root)
        {
            try
            {
                string p = Path.Combine(root, "models", DepthModelFile);
                if (!File.Exists(p)) return false;
                FileInfo fi = new FileInfo(p);
                if (fi.Length != DepthModelSize) return false;
                return string.Equals(ComputeSha256(p), DepthModelSha256, StringComparison.OrdinalIgnoreCase);
            }
            catch
            {
                return false;
            }
        }

        // ---------------- payload ----------------

        private static Stream PayloadStream()
        {
            Assembly asm = Assembly.GetExecutingAssembly();
            return asm.GetManifestResourceStream("Payload");
        }

        private static void ExtractPayload(string target)
        {
            using (Stream s = PayloadStream())
            {
                if (s == null) throw new InvalidOperationException("The installer payload is missing. / 安装包不完整：缺少 payload 资源。");
                using (ZipArchive zip = new ZipArchive(s, ZipArchiveMode.Read))
                {
                    foreach (ZipArchiveEntry entry in zip.Entries)
                    {
                        if (entry.FullName.EndsWith("/")) continue;
                        string rel = entry.FullName.Replace('/', Path.DirectorySeparatorChar);
                        string dest = Path.Combine(target, rel);
                        string dir = Path.GetDirectoryName(dest);
                        if (!string.IsNullOrEmpty(dir)) Directory.CreateDirectory(dir);
                        using (Stream src = entry.Open())
                        using (FileStream dst = File.Create(dest))
                        {
                            src.CopyTo(dst);
                        }
                    }
                }
            }
        }

        // ---------------- install ----------------

        public static InstallReport Install(InstallOptions o, Action<float, string> progress)
        {
            InstallReport report = new InstallReport();
            report.Root = o.Root;
            string temp = Path.Combine(Path.GetTempPath(), "mos-suite-" + Guid.NewGuid().ToString("N").Substring(0, 8));
            try
            {
                KillHelpers();
                Directory.CreateDirectory(o.Root);

                progress(0.04f, L10n.T("progress.extract"));
                ExtractPayload(temp);

                // Retire merged helper (mos_opticalflares -> mos_lightfactory v1.1.0)
                for (int r = 0; r < RetiredHelpers.Length; r++)
                {
                    RetireLegacyFile(o.Root, "helpers", "helpers_disabled", RetiredHelpers[r]);
                }

                List<string> relative = new List<string>();
                int selected = 0;
                foreach (ComponentInfo c in o.Components)
                {
                    if (c.Selected) selected++;
                }
                bool anyHelper = HasAnyHelper(o);
                bool anyAiDepth = HasAnyAiDepth(o);
                report.InstalledAnyAiDepth = anyAiDepth;

                float phaseEnd = (o.DownloadDepthModel && anyAiDepth) ? 0.58f : 0.84f;
                float span = phaseEnd - 0.08f;
                float step = span / Math.Max(1, selected + (anyHelper ? 1 : 0));
                float done = 0.08f;

                string namesLang = L10n.ResolveNames(o.NamesLanguage);
                string paramsLang = L10n.ResolveParams(o.ParamsLanguage);
                string variant = Variant(namesLang, paramsLang);

                foreach (ComponentInfo c in o.Components)
                {
                    if (!c.Selected) continue;

                    if (!string.IsNullOrEmpty(c.LegacyWasm))
                    {
                        RetireLegacyFile(o.Root, "Plug-ins", "Plug-ins-disabled", c.LegacyWasm);
                    }

                    if (c.IsHelper)
                    {
                        progress(done, L10n.F("progress.helper", c.Name(namesLang)));
                        string helperSrc = Path.Combine(temp, "helpers", c.HelperExe);
                        if (!File.Exists(helperSrc)) throw new FileNotFoundException("Payload entry missing: " + helperSrc);
                        string helpersDir = Path.Combine(o.Root, "helpers");
                        Directory.CreateDirectory(helpersDir);
                        File.Copy(helperSrc, Path.Combine(helpersDir, c.HelperExe), true);
                        relative.Add("helpers\\" + c.HelperExe);
                        report.InstalledAnyHelper = true;
                    }
                    else
                    {
                        progress(done, L10n.F("progress.copy", c.Name(namesLang)));
                        string src = Path.Combine(temp, "plug-ins", variant, c.Wasm);
                        if (!File.Exists(src)) throw new FileNotFoundException("Payload entry missing: " + src);
                        string dst = Path.Combine(o.Root, "Plug-ins", c.Wasm);
                        Directory.CreateDirectory(Path.GetDirectoryName(dst));
                        File.Copy(src, dst, true);
                        relative.Add("Plug-ins\\" + c.Wasm);
                    }

                    if (!string.IsNullOrEmpty(c.CompanionScript))
                    {
                        string cSrc = Path.Combine(temp, "scripts", "ScriptUI Panels", c.CompanionScript);
                        if (File.Exists(cSrc))
                        {
                            string panelsDir = Path.Combine(o.Root, "Scripts", "ScriptUI Panels");
                            Directory.CreateDirectory(panelsDir);
                            File.Copy(cSrc, Path.Combine(panelsDir, c.CompanionScript), true);
                            relative.Add("Scripts\\ScriptUI Panels\\" + c.CompanionScript);
                        }
                    }

                    report.InstalledCount++;
                    done += step;
                }

                if (anyHelper)
                {
                    progress(done, L10n.T("progress.script"));
                    string jsxSrc = Path.Combine(temp, "scripts", StartupScript);
                    if (File.Exists(jsxSrc))
                    {
                        string startupDir = Path.Combine(o.Root, "Scripts", "Startup");
                        Directory.CreateDirectory(startupDir);
                        File.Copy(jsxSrc, Path.Combine(startupDir, StartupScript), true);
                        relative.Add("Scripts\\Startup\\" + StartupScript);
                    }
                }

                if (anyAiDepth)
                {
                    string workerSrc = Path.Combine(temp, "models", DepthWorkerScript);
                    if (File.Exists(workerSrc))
                    {
                        string modelsDir = Path.Combine(o.Root, "models");
                        Directory.CreateDirectory(modelsDir);
                        File.Copy(workerSrc, Path.Combine(modelsDir, DepthWorkerScript), true);
                        relative.Add("models\\" + DepthWorkerScript);
                    }
                }

                progress(phaseEnd + 0.02f, L10n.T("progress.manual"));
                CopyManual(temp, o.Root, "zh", "安装说明.md", relative);
                CopyManual(temp, o.Root, "en", "Install-Guide.md", relative);

                progress(phaseEnd + 0.05f, L10n.T("progress.config"));
                WriteConfig(o, relative);

                progress(phaseEnd + 0.08f, L10n.T("progress.verify"));
                foreach (string rel in relative)
                {
                    string full = Path.Combine(o.Root, rel);
                    if (!File.Exists(full)) throw new IOException("Verification failed: " + full);
                }

                if (o.DownloadDepthModel && anyAiDepth)
                {
                    if (IsDepthModelValid(o.Root))
                    {
                        report.ModelStatus = "present";
                    }
                    else
                    {
                        string dlErr;
                        bool dlOk = DownloadDepthModel(o.Root, o.ModelMirror, progress, phaseEnd + 0.10f, 0.99f, out dlErr);
                        if (dlOk)
                        {
                            report.ModelStatus = "downloaded";
                        }
                        else
                        {
                            report.ModelStatus = "failed";
                            report.ModelError = dlErr;
                        }
                    }
                }

                progress(1f, L10n.T("progress.done"));
                report.Ok = true;
                return report;
            }
            catch (Exception ex)
            {
                report.Ok = false;
                report.Error = DescribeError(ex);
                return report;
            }
            finally
            {
                try
                {
                    if (Directory.Exists(temp)) Directory.Delete(temp, true);
                }
                catch { }
            }
        }

        private static bool DownloadDepthModel(string root, string mirrorMode, Action<float, string> progress, float pStart, float pEnd, out string error)
        {
            error = "";
            try
            {
                // Ensure TLS 1.2 on older .NET Framework runtimes
                ServicePointManager.SecurityProtocol |= (SecurityProtocolType)3072;
            }
            catch { }

            string[] urls;
            if (mirrorMode == "hf") urls = new string[] { DepthModelUrlHf };
            else if (mirrorMode == "mirror") urls = new string[] { DepthModelUrlMirror };
            else urls = new string[] { DepthModelUrlHf, DepthModelUrlMirror };

            string modelsDir = Path.Combine(root, "models");
            Directory.CreateDirectory(modelsDir);
            string dest = Path.Combine(modelsDir, DepthModelFile);
            string part = dest + ".part";

            for (int u = 0; u < urls.Length; u++)
            {
                try
                {
                    progress(pStart, L10n.T("progress.modelStart"));
                    HttpWebRequest req = (HttpWebRequest)WebRequest.Create(urls[u]);
                    req.Timeout = 30000;
                    req.ReadWriteTimeout = 60000;
                    req.AllowAutoRedirect = true;
                    req.UserAgent = "MOS-Suite-Setup/" + SuiteVersion;

                    using (HttpWebResponse resp = (HttpWebResponse)req.GetResponse())
                    using (Stream rs = resp.GetResponseStream())
                    using (FileStream fs = File.Create(part))
                    {
                        long total = resp.ContentLength > 0 ? resp.ContentLength : DepthModelSize;
                        byte[] buf = new byte[65536];
                        long received = 0;
                        int lastPct = -1;
                        int read;
                        while ((read = rs.Read(buf, 0, buf.Length)) > 0)
                        {
                            fs.Write(buf, 0, read);
                            received += read;
                            int pct = (int)Math.Min(100, (received * 100L) / Math.Max(1L, total));
                            if (pct != lastPct)
                            {
                                lastPct = pct;
                                float frac = pStart + (pEnd - pStart) * 0.9f * (pct / 100f);
                                progress(frac, L10n.F("progress.modelDl", received / 1048576.0, total / 1048576.0, pct));
                            }
                        }
                    }

                    progress(pStart + (pEnd - pStart) * 0.95f, L10n.T("progress.modelVerify"));
                    string sha = ComputeSha256(part);
                    if (!string.Equals(sha, DepthModelSha256, StringComparison.OrdinalIgnoreCase))
                    {
                        try { if (File.Exists(part)) File.Delete(part); } catch { }
                        error = "SHA-256 mismatch: " + sha;
                        continue;
                    }

                    if (File.Exists(dest)) File.Delete(dest);
                    File.Move(part, dest);
                    return true;
                }
                catch (Exception ex)
                {
                    try { if (File.Exists(part)) File.Delete(part); } catch { }
                    error = ex.Message;
                }
            }
            return false;
        }

        private static string ComputeSha256(string path)
        {
            using (SHA256 sha = SHA256.Create())
            using (FileStream fs = File.OpenRead(path))
            {
                byte[] hash = sha.ComputeHash(fs);
                StringBuilder sb = new StringBuilder(hash.Length * 2);
                for (int i = 0; i < hash.Length; i++) sb.Append(hash[i].ToString("x2"));
                return sb.ToString();
            }
        }

        private static void RetireLegacyFile(string root, string srcSub, string dstSub, string fileName)
        {
            try
            {
                string src = Path.Combine(root, srcSub, fileName);
                if (!File.Exists(src)) return;
                string disabledDir = Path.Combine(root, dstSub);
                Directory.CreateDirectory(disabledDir);
                string dst = Path.Combine(disabledDir, fileName);
                if (File.Exists(dst)) File.Delete(dst);
                File.Move(src, dst);
            }
            catch { }
        }

        private static void CopyManual(string temp, string root, string lang, string fileName, List<string> relative)
        {
            string src = Path.Combine(temp, "manual", lang, fileName);
            if (!File.Exists(src)) return;
            string rel = Path.Combine(RecordDir, "manual", lang, fileName);
            string dst = Path.Combine(root, rel);
            Directory.CreateDirectory(Path.GetDirectoryName(dst));
            File.Copy(src, dst, true);
            relative.Add(rel);
        }

        private static string DescribeError(Exception ex)
        {
            string message = ex.Message;
            if (ex is IOException || ex is UnauthorizedAccessException)
            {
                message = message + "\r\n\r\n" + L10n.T("err.helperRunning");
            }
            return message;
        }

        private static void WriteConfig(InstallOptions o, List<string> relative)
        {
            StringBuilder components = new StringBuilder();
            foreach (ComponentInfo c in o.Components)
            {
                if (!c.Selected) continue;
                if (components.Length > 0) components.Append(", ");
                components.Append("\"" + c.Id + "\": \"" + Json(c.Version) + "\"");
            }

            StringBuilder files = new StringBuilder();
            foreach (string rel in relative)
            {
                if (files.Length > 0) files.Append(", ");
                files.Append("\"" + Json(rel) + "\"");
            }

            StringBuilder sb = new StringBuilder();
            sb.AppendLine("{");
            sb.AppendLine("  \"schema\": 2,");
            sb.AppendLine("  \"suiteVersion\": \"" + SuiteVersion + "\",");
            sb.AppendLine("  \"namesLanguage\": \"" + Json(o.NamesLanguage) + "\",");
            sb.AppendLine("  \"paramsLanguage\": \"" + Json(o.ParamsLanguage) + "\",");
            sb.AppendLine("  \"namesResolved\": \"" + Json(L10n.ResolveNames(o.NamesLanguage)) + "\",");
            sb.AppendLine("  \"paramsResolved\": \"" + Json(L10n.ResolveParams(o.ParamsLanguage)) + "\",");
            sb.AppendLine("  \"effectsLanguage\": \"" + Json(L10n.ResolveNames(o.NamesLanguage)) + "\",");
            sb.AppendLine("  \"installerLanguage\": \"" + Json(L10n.UiLang) + "\",");
            sb.AppendLine("  \"installedAt\": \"" + DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + "\",");
            sb.AppendLine("  \"root\": \"" + Json(o.Root) + "\",");
            sb.AppendLine("  \"components\": { " + components + " },");
            sb.AppendLine("  \"files\": [" + files + "]");
            sb.AppendLine("}");

            string root = o.Root;
            Directory.CreateDirectory(Path.Combine(root, RecordDir));
            File.WriteAllText(Path.Combine(root, ConfigName), sb.ToString(), new UTF8Encoding(false));
            File.WriteAllText(Path.Combine(root, RecordDir, "install.json"), sb.ToString(), new UTF8Encoding(false));
        }

        private static string Json(string value)
        {
            return value.Replace("\\", "\\\\").Replace("\"", "\\\"");
        }

        // ---------------- uninstall ----------------

        public static InstallReport Uninstall(string root, Action<float, string> progress)
        {
            InstallReport report = new InstallReport();
            report.Root = root;
            try
            {
                progress(0.10f, L10n.T("progress.config"));
                KillHelpers();
                InstallState state = Detect(root);
                List<string> files = new List<string>(state.Files);

                List<string> known = new List<string>();
                known.Add("Plug-ins\\mos_shrink.wasm");
                known.Add("Plug-ins\\mos_rain.wasm");
                known.Add("Plug-ins\\mos_lens.wasm");
                known.Add("helpers\\effectcraft-helper-mos-opticalflares.exe");
                foreach (ComponentInfo c in Components())
                {
                    if (c.IsHelper) known.Add("helpers\\" + c.HelperExe);
                    else if (!string.IsNullOrEmpty(c.Wasm)) known.Add("Plug-ins\\" + c.Wasm);
                    if (!string.IsNullOrEmpty(c.CompanionScript)) known.Add("Scripts\\ScriptUI Panels\\" + c.CompanionScript);
                }
                known.Add("Scripts\\Startup\\" + StartupScript);
                known.Add("models\\" + DepthWorkerScript);
                known.Add(Path.Combine(RecordDir, "manual", "zh", "安装说明.md"));
                known.Add(Path.Combine(RecordDir, "manual", "en", "Install-Guide.md"));

                foreach (string f in known)
                {
                    if (!files.Contains(f)) files.Add(f);
                }

                int i = 0;
                foreach (string rel in files)
                {
                    progress(0.18f + 0.68f * (i / (float)Math.Max(1, files.Count)), L10n.F("progress.remove", Path.GetFileName(rel)));
                    // Keep the large user-downloaded ONNX model intact on uninstall
                    if (rel.IndexOf(DepthModelFile, StringComparison.OrdinalIgnoreCase) >= 0) { i++; continue; }
                    string full = Path.Combine(root, rel);
                    try
                    {
                        if (File.Exists(full)) File.Delete(full);
                    }
                    catch { }
                    i++;
                }

                string record = Path.Combine(root, RecordDir);
                try { if (Directory.Exists(record)) Directory.Delete(record, true); } catch { }
                string cfg = Path.Combine(root, ConfigName);
                try { if (File.Exists(cfg)) File.Delete(cfg); } catch { }

                progress(1f, L10n.T("progress.done"));
                report.Ok = true;
                return report;
            }
            catch (Exception ex)
            {
                report.Ok = false;
                report.Error = ex.Message;
                return report;
            }
        }

        // ---------------- state ----------------

        public static InstallState Detect(string root)
        {
            InstallState state = new InstallState();
            state.Root = root;
            string cfg = Path.Combine(root, ConfigName);
            if (!File.Exists(cfg))
            {
                return state;
            }
            state.Installed = true;
            string text = File.ReadAllText(cfg, Encoding.UTF8);
            state.SuiteVersion = Match(text, "suiteVersion");
            string names = Match(text, "namesLanguage");
            if (names == "en" || names == "system") state.NamesLanguage = names;
            string parameters = Match(text, "paramsLanguage");
            if (parameters == "zh" || parameters == "en" || parameters == "system") state.ParamsLanguage = parameters;
            if (names.Length == 0 && parameters.Length == 0)
            {
                string legacy = Match(text, "effectsLanguage");
                if (legacy == "en") state.NamesLanguage = "en";
                if (legacy == "en" || legacy == "zh") state.ParamsLanguage = legacy;
            }

            Match m = Regex.Match(text, "\"files\"\\s*:\\s*\\[(.*?)\\]", RegexOptions.Singleline);
            if (m.Success)
            {
                foreach (Match item in Regex.Matches(m.Groups[1].Value, "\"((?:[^\"\\\\]|\\\\.)*)\""))
                {
                    state.Files.Add(item.Groups[1].Value.Replace("\\\\", "\\"));
                }
            }
            return state;
        }

        private static string Match(string text, string key)
        {
            Match m = Regex.Match(text, "\"" + key + "\"\\s*:\\s*\"([^\"]*)\"");
            return m.Success ? m.Groups[1].Value : "";
        }

        // ---------------- helpers ----------------

        public static void KillHelpers()
        {
            for (int i = 0; i < AllHelperProcessNames.Length; i++)
            {
                Process[] list = Process.GetProcessesByName(AllHelperProcessNames[i]);
                foreach (Process p in list)
                {
                    try
                    {
                        p.Kill();
                        p.WaitForExit(2000);
                    }
                    catch { }
                    finally { p.Dispose(); }
                }
            }
        }

        public static void OpenFolder(string path)
        {
            try
            {
                if (Directory.Exists(path)) Process.Start("explorer.exe", "\"" + path + "\"");
            }
            catch { }
        }
    }
}
