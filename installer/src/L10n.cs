// SPDX-License-Identifier: Apache-2.0
// Copyright (C) 2026 MOSSLS

// L10n.cs — bilingual strings (zh / en) for the MOS Suite 2.0.0 step-by-step M3 wizard.
// Note: kept C# 5 compatible for Windows inbox .NET Framework csc.exe.
using System;
using System.Collections.Generic;
using System.Globalization;

namespace MosSuite
{
    internal static class L10n
    {
        public static string UiLang = "zh";

        private static readonly Dictionary<string, string> Zh = new Dictionary<string, string>
        {
            { "app.title", "MOS 套件" },
            { "app.subtitle", "EffectCraft v2.0 效果合集" },
            { "close.tip", "关闭" },
            { "min.tip", "最小化" },

            // Navigation Rail steps
            { "step.welcome", "欢迎" },
            { "step.language", "语言设置" },
            { "step.effects", "选择效果" },
            { "step.location", "安装位置" },
            { "step.install", "安装" },
            { "step.counter", "步骤 {0} / 4" },

            // Step 1: Welcome
            { "welcome.title", "欢迎使用 MOS 效果套件 v2.0.0" },
            { "welcome.body", "包含 39 款专为 EffectCraft 打造的开源效果（34 个外部助手 + 5 个 WASM），重新整理为 8 大分组；已移除「MOS 效果」与「MOS 液态」，并将「镜头光晕」并入「光工厂」。" },
            { "welcome.group.3d", "MOS 3D（3）· 消散、Mir、Particular" },
            { "welcome.group.repair", "MOS 修复（2）· 去带、去闪烁" },
            { "welcome.group.light", "MOS 光效（4）· 深层辉光、光工厂、扫光、射光" },
            { "welcome.group.deform", "MOS 形变（8）· 抖动、收缩、涟漪、雨滴、透镜…" },
            { "welcome.group.blur", "MOS 模糊（5）· 模糊、散景、方向、径向、Z 模糊" },
            { "welcome.group.vfx", "MOS 视效（6）· 阴影、灯光混合、打光、光影重构…" },
            { "welcome.group.color", "MOS 调色（3）· 调色台、Looks、色彩鲜艳" },
            { "welcome.group.stylize", "MOS 风格化（8）· 半调、像素排序、Twitch…" },
            { "welcome.installed", "检测到已安装 v{0}（名称：{1} · 参数：{2}）" },
            { "welcome.fresh", "尚未安装 · 默认安装到当前用户的 EffectCraft 目录" },

            // Step 2: Language
            { "lang.title", "选择效果语言" },
            { "lang.body", "可以分开设置效果面板中的名称语言，以及右侧控件栏里的参数语言。" },
            { "lang.names", "效果名称" },
            { "lang.names.hint", "决定效果栏里的分组名与效果名；选「跟随系统」时跟随 Windows 显示语言。" },
            { "lang.params", "参数语言" },
            { "lang.params.hint", "决定效果控件里的参数名与下拉选项；非中文系统默认显示英文。" },
            { "lang.system", "跟随系统" },
            { "lang.chinese", "中文" },
            { "lang.english", "English" },
            { "lang.preview.label", "面板预览" },

            // Step 3: Effects
            { "effects.title", "选择要安装的效果" },
            { "effects.body", "滚动列表点击卡片勾选或取消，稍后可随时重新运行安装程序增删组件。" },
            { "effects.selectAll", "全选" },
            { "effects.selectNone", "全不选" },
            { "effects.count", "已选 {0} / {1}" },
            { "effects.helperTag", "外部助手" },
            { "effects.wasmTag", "WASM" },
            { "effects.installedTag", "已装" },
            { "effects.customUiTag", "交互 UI" },
            { "effects.aiTag", "AI 深度" },

            // Step 4: Location & Review
            { "loc.title", "确认安装位置与选项" },
            { "loc.body", "仅写入 Plug-ins、helpers、Scripts 与 models，不会影响其他插件或工程文件。" },
            { "loc.folder", "目标文件夹" },
            { "loc.browse", "更改…" },
            { "loc.found", "已检测到 EffectCraft 配置目录" },
            { "loc.willCreate", "该目录尚无配置，安装时将自动创建所需子文件夹" },
            { "loc.summary", "安装摘要" },
            { "loc.summary.lang", "语言配置：名称 {0} · 参数 {1}" },
            { "loc.summary.count", "选中效果：{0} 个（含 {1} 个外部助手与自动加载脚本）" },
            { "loc.summary.countWasmOnly", "选中效果：{0} 个（全部为轻量 WASM 插件）" },
            { "loc.model.check", "在线下载 Depth Anything V2 Small 深度模型（约 94.5 MB，用于光影重构 / Z 模糊）" },
            { "loc.model.present", "检测到已安装且校验通过的 AI 深度模型，无需重复下载。" },
            { "loc.model.source", "下载源：" },
            { "loc.model.auto", "自动" },
            { "loc.model.hf", "Hugging Face" },
            { "loc.model.mirror", "hf-mirror" },

            // Step 5: Working / Done / Error
            { "work.title", "正在安装 MOS 套件" },
            { "work.sub", "正在写入插件文件、配置与可选模型，请稍候…" },
            { "work.uninstalling", "正在卸载 MOS 套件" },
            { "done.title", "安装完成" },
            { "done.body", "已成功安装 {0} 个效果。请重启 EffectCraft 以加载全部插件。" },
            { "done.helperTip", "提示：若在已打开的窗口加载外部助手，可执行「效果 ▸ 扫描效果辅助程序…」并确认已允许脚本读写文件。mos_particular / mos_looks / mos_调色台 的交互 UI 需配合 EffectCraft-m（官方 0.27.0 回退为普通控件）。" },
            { "done.modelOk", "AI 深度模型已下载并通过 SHA-256 校验（需要 Python + onnxruntime + numpy）。" },
            { "done.modelSkip", "未下载 AI 深度模型：可随时手动下载 depth_anything_v2_small.onnx（见安装说明）放入 models\\ 目录。" },
            { "done.modelFail", "插件已安装完成，但 AI 深度模型下载失败：{0}。你可参考安装说明手动下载放入 models\\ 目录。" },
            { "err.title", "安装未完成" },
            { "err.helperRunning", "请先完全退出 EffectCraft（以及正在运行的 effectcraft-helper-mos-* 进程），然后点击重试。" },

            // Uninstall dialog & completion
            { "unin.title", "卸载 MOS 套件？" },
            { "unin.body", "将移除 MOS 套件的全部 39 个效果、随附脚本、深度 worker 与语言配置文件；94.5 MB 的 depth_anything_v2_small.onnx 模型文件会保留在 models\\ 中（可按需手动删除）。" },
            { "unin.done", "已卸载完成" },
            { "unin.doneBody", "已从目录中清理 MOS 套件的插件与配置文件。" },
            { "unin.failed", "卸载未完成" },

            // Buttons
            { "btn.start", "开始配置" },
            { "btn.next", "下一步" },
            { "btn.back", "上一步" },
            { "btn.install", "开始安装" },
            { "btn.apply", "应用并安装" },
            { "btn.cancel", "取消" },
            { "btn.close", "完成" },
            { "btn.open", "打开文件夹" },
            { "btn.retry", "重试" },
            { "btn.uninstall", "卸载已安装" },

            // Labels & Progress
            { "names.zh", "中文" },
            { "names.en", "英文" },
            { "params.zh", "中文" },
            { "params.en", "English" },
            { "progress.extract", "正在解包安装资源…" },
            { "progress.copy", "正在安装 {0}…" },
            { "progress.helper", "正在安装外部助手 {0}…" },
            { "progress.remove", "正在移除 {0}…" },
            { "progress.script", "正在写入自动加载与随附脚本…" },
            { "progress.manual", "正在写入双语使用说明…" },
            { "progress.config", "正在写入语言配置文件…" },
            { "progress.modelStart", "正在连接并下载 AI 深度模型…" },
            { "progress.modelDl", "正在下载深度模型：{0:F1} / {1:F1} MB（{2}%）…" },
            { "progress.modelVerify", "正在校验深度模型 SHA-256…" },
            { "progress.verify", "正在校验文件完整性…" },
            { "progress.done", "全部完成" }
        };

        private static readonly Dictionary<string, string> En = new Dictionary<string, string>
        {
            { "app.title", "MOS Suite" },
            { "app.subtitle", "EffectCraft v2.0 Pack" },
            { "close.tip", "Close" },
            { "min.tip", "Minimize" },

            // Navigation Rail steps
            { "step.welcome", "Welcome" },
            { "step.language", "Language" },
            { "step.effects", "Effects" },
            { "step.location", "Location" },
            { "step.install", "Install" },
            { "step.counter", "Step {0} of 4" },

            // Step 1: Welcome
            { "welcome.title", "Welcome to MOS Effects Suite v2.0.0" },
            { "welcome.body", "39 open-source effects built for EffectCraft (34 external helpers + 5 WASM) across 8 groups. MOS Effects and MOS Liquid are merged out, and Optical Flares is merged into Light Factory." },
            { "welcome.group.3d", "MOS 3D (3) · Dissolve, Mir, Particular" },
            { "welcome.group.repair", "MOS Repair (2) · Deband, Deflicker" },
            { "welcome.group.light", "MOS Light (4) · Deep Glow, Light Factory, Sweep, Shine" },
            { "welcome.group.deform", "MOS Deform (8) · Shake, Warp, Ripple, Rain, Lens…" },
            { "welcome.group.blur", "MOS Blur (5) · Blur, Bokeh, Dir, Radial, Z-Blur" },
            { "welcome.group.vfx", "MOS VFX (6) · Shadow, Light Mix, Rim, Relight…" },
            { "welcome.group.color", "MOS Color (3) · Colorista, Looks, Vibrance" },
            { "welcome.group.stylize", "MOS Stylize (8) · Halftone, Pixel Sort, Twitch…" },
            { "welcome.installed", "Installed v{0} detected (names: {1} · params: {2})" },
            { "welcome.fresh", "Not installed yet · Defaults to your EffectCraft user folder" },

            // Step 2: Language
            { "lang.title", "Choose effect languages" },
            { "lang.body", "Set the Effects panel display names and the parameter controls language independently." },
            { "lang.names", "Effect names" },
            { "lang.names.hint", "Controls group and effect names in the Effects panel; System follows Windows." },
            { "lang.params", "Parameter language" },
            { "lang.params.hint", "Controls parameter labels and dropdowns; defaults to English on non-Chinese systems." },
            { "lang.system", "System" },
            { "lang.chinese", "中文" },
            { "lang.english", "English" },
            { "lang.preview.label", "Panel preview" },

            // Step 3: Effects
            { "effects.title", "Select effects to install" },
            { "effects.body", "Scroll and toggle cards to pick what you need. Re-run setup anytime to add or remove effects." },
            { "effects.selectAll", "Select all" },
            { "effects.selectNone", "Clear" },
            { "effects.count", "{0} / {1} selected" },
            { "effects.helperTag", "Helper" },
            { "effects.wasmTag", "WASM" },
            { "effects.installedTag", "Installed" },
            { "effects.customUiTag", "Custom UI" },
            { "effects.aiTag", "AI Depth" },

            // Step 4: Location & Review
            { "loc.title", "Confirm location & options" },
            { "loc.body", "Writes only to Plug-ins, helpers, Scripts and models. Other plug-ins and projects remain untouched." },
            { "loc.folder", "Target folder" },
            { "loc.browse", "Change…" },
            { "loc.found", "Existing EffectCraft folder detected" },
            { "loc.willCreate", "No settings here yet — required subfolders will be created automatically" },
            { "loc.summary", "Install summary" },
            { "loc.summary.lang", "Languages: names {0} · params {1}" },
            { "loc.summary.count", "Effects: {0} selected (includes {1} external helper(s) + startup script)" },
            { "loc.summary.countWasmOnly", "Effects: {0} selected (all lightweight WASM plug-ins)" },
            { "loc.model.check", "Download Depth Anything V2 Small model (~94.5 MB, for Relight / Z-Blur)" },
            { "loc.model.present", "Verified AI depth model is already installed — no re-download needed." },
            { "loc.model.source", "Mirror:" },
            { "loc.model.auto", "Auto" },
            { "loc.model.hf", "Hugging Face" },
            { "loc.model.mirror", "hf-mirror" },

            // Step 5: Working / Done / Error
            { "work.title", "Installing MOS Suite" },
            { "work.sub", "Copying effect binaries, settings and optional model…" },
            { "work.uninstalling", "Uninstalling MOS Suite" },
            { "done.title", "Installation complete" },
            { "done.body", "Successfully installed {0} effect(s). Restart EffectCraft to load everything." },
            { "done.helperTip", "Tip: Run Effects ▸ Scan Effect Helpers… to refresh helpers inside an open window (enable script file access in Settings). Custom UI panels in particular/looks/colorista require EffectCraft-m (official 0.27.0 falls back to standard controls)." },
            { "done.modelOk", "AI depth model downloaded and SHA-256 verified (requires Python + onnxruntime + numpy)." },
            { "done.modelSkip", "AI depth model skipped: you can manually place depth_anything_v2_small.onnx into models\\ later (see Install Guide)." },
            { "done.modelFail", "Effects installed, but AI depth model download failed: {0}. See Install Guide for manual download steps." },
            { "err.title", "Installation did not finish" },
            { "err.helperRunning", "Quit EffectCraft completely (and end any running effectcraft-helper-mos-* processes), then press Retry." },

            // Uninstall dialog & completion
            { "unin.title", "Uninstall MOS Suite?" },
            { "unin.body", "Removes all 39 MOS effects, companion scripts, depth worker and language settings. The 94.5 MB depth_anything_v2_small.onnx model in models\\ is kept (delete manually if desired)." },
            { "unin.done", "Uninstall complete" },
            { "unin.doneBody", "All MOS Suite files and settings have been removed from the target folder." },
            { "unin.failed", "Uninstall did not finish" },

            // Buttons
            { "btn.start", "Get started" },
            { "btn.next", "Next" },
            { "btn.back", "Back" },
            { "btn.install", "Install" },
            { "btn.apply", "Apply & install" },
            { "btn.cancel", "Cancel" },
            { "btn.close", "Done" },
            { "btn.open", "Open folder" },
            { "btn.retry", "Retry" },
            { "btn.uninstall", "Uninstall" },

            // Labels & Progress
            { "names.zh", "Chinese" },
            { "names.en", "English" },
            { "params.zh", "Chinese" },
            { "params.en", "English" },
            { "progress.extract", "Unpacking installer payload…" },
            { "progress.copy", "Installing {0}…" },
            { "progress.helper", "Installing helper {0}…" },
            { "progress.remove", "Removing {0}…" },
            { "progress.script", "Installing helper & companion scripts…" },
            { "progress.manual", "Writing bilingual manuals…" },
            { "progress.config", "Writing language configuration…" },
            { "progress.modelStart", "Connecting to download AI depth model…" },
            { "progress.modelDl", "Downloading depth model: {0:F1} / {1:F1} MB ({2}%)…" },
            { "progress.modelVerify", "Verifying depth model SHA-256…" },
            { "progress.verify", "Verifying installed files…" },
            { "progress.done", "All done" }
        };

        public static string T(string key)
        {
            Dictionary<string, string> table = UiLang == "en" ? En : Zh;
            string value;
            return table.TryGetValue(key, out value) ? value : key;
        }

        public static string F(string key, params object[] args)
        {
            return string.Format(T(key), args);
        }

        public static string SystemLanguage()
        {
            string code = CultureInfo.CurrentUICulture.TwoLetterISOLanguageName;
            return code == "zh" ? "zh" : "en";
        }

        public static string ResolveNames(string raw)
        {
            return raw == "en" ? "en" : SystemLanguage();
        }

        public static string ResolveParams(string raw)
        {
            if (raw == "zh" || raw == "en") return raw;
            return SystemLanguage();
        }

        public static string NamesLabel(string lang)
        {
            return T(lang == "en" ? "names.en" : "names.zh");
        }

        public static string ParamsLabel(string lang)
        {
            return T(lang == "en" ? "params.en" : "params.zh");
        }

        public static string EffectName(string id, string lang)
        {
            bool en = lang == "en";
            switch (id)
            {
                // 3D
                case "dissolve":     return en ? "mos_dissolve" : "mos_消散";
                case "mir":          return "mos_mir";
                case "particular":   return "mos_particular";
                // Repair
                case "deband":       return en ? "mos_deband" : "mos_去带";
                case "deflicker":    return en ? "mos_deflicker" : "mos_去闪烁";
                // Light
                case "deepglow":     return en ? "mos_deepglow" : "mos_深层辉光";
                case "lightfactory": return en ? "mos_lightfactory" : "mos_光工厂";
                case "lightsweep":   return en ? "mos_lightsweep" : "mos_扫光";
                case "shine":        return en ? "mos_shine" : "mos_射光";
                // Deform
                case "shake":        return en ? "mos_shake" : "mos_抖动";
                case "shrink":       return "mos_收缩";
                case "ripple":       return en ? "mos_ripple" : "mos_涟漪";
                case "rain":         return en ? "mos_rain" : "mos_雨滴";
                case "lens":         return en ? "mos_lens" : "mos_透镜";
                case "linearwipe":   return en ? "mos_linearwipe" : "mos_线性擦除";
                case "wipecircle":   return en ? "mos_wipecircle" : "mos_圆形擦除";
                case "warpchroma":   return en ? "mos_warpchroma" : "mos_色散扭曲";
                // Blur
                case "blur":         return en ? "mos_blur" : "mos_模糊";
                case "bokeh":        return en ? "mos_bokeh" : "mos_散景";
                case "dirblur":      return en ? "mos_dirblur" : "mos_方向模糊";
                case "radialblur":   return en ? "mos_radialblur" : "mos_径向模糊";
                case "zblur":        return en ? "mos_zblur" : "mos_z模糊";
                // VFX
                case "shadow":       return en ? "mos_shadow" : "mos_阴影";
                case "lightmix":     return en ? "mos_lightmix" : "mos_灯光混合";
                case "rimlight":     return en ? "mos_rimlight" : "mos_打光";
                case "shadowstudio": return en ? "mos_shadowstudio" : "mos_多层阴影";
                case "normalmap":    return en ? "mos_normalmap" : "mos_法线贴图";
                case "relight":      return en ? "mos_relight" : "mos_光影重构";
                // Color
                case "colorista":    return en ? "mos_colorista" : "mos_调色台";
                case "looks":        return "mos_looks";
                case "vibrance":     return en ? "mos_vibrance" : "mos_色彩鲜艳";
                // Stylize
                case "halftone":     return en ? "mos_halftone" : "mos_半调网点";
                case "pixelsort":    return en ? "mos_pixelsort" : "mos_像素排序";
                case "posterize":    return en ? "mos_posterize" : "mos_色调分离";
                case "psykoblobs":   return en ? "mos_psykoblobs" : "mos_液态斑块";
                case "scanlines":    return en ? "mos_scanlines" : "mos_扫描线";
                case "texturecells": return en ? "mos_texturecells" : "mos_细胞纹理";
                case "twitch":       return "mos_twitch";
                case "vignette":     return en ? "mos_vignette" : "mos_暗角";
            }
            return id;
        }

        public static string GroupName(string group, string lang)
        {
            bool en = lang == "en";
            if (group == "3d")      return "MOS 3D";
            if (group == "repair")  return en ? "MOS Repair" : "MOS 修复";
            if (group == "light")   return en ? "MOS Light" : "MOS 光效";
            if (group == "deform")  return en ? "MOS Deform" : "MOS 形变";
            if (group == "blur")    return en ? "MOS Blur" : "MOS 模糊";
            if (group == "color")   return en ? "MOS Color" : "MOS 调色";
            if (group == "stylize") return en ? "MOS Stylize" : "MOS 风格化";
            return en ? "MOS VFX" : "MOS 视效";
        }
    }
}
