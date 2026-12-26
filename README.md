# Google Video Studio（谷歌生态精品 AI 视频全自动生产最佳实践）

[![License: MITNC-1.1](https://img.shields.io/badge/License-MITNC--1.1-red.svg)](https://github.com/the-shop/mitnc/blob/v1.1/LICENSE)

> **核心目标**：既不为了省用量而牺牲质感，也不为了堆算力而盲目消耗；而是依托 **Google 生态（Colab GPU + Google Drive + Lyria 3.5 + Veo）** 与 **本机精工后期**，通过 **全自动「生成 → 逐帧目视质检 → 缺陷返工 → 终审封装」闭环（Agent Loop）**，在尽量无需人工介入的前提下，直接交付达到 **100/100 博物馆/纪录片级水准、可直接发布** 的短视频成片。

## 为什么需要这套工作流？

绝大多数 AI 视频工具一键生成的视频之所以显得“廉价”，通常死在五个环节：
1. **单一模型硬扛所有镜头**：大场面很稳，但近景特写、人手交互、冷门道具瞬间穿模。
2. **直接混入 AI 视频原生音轨**：极易混入外语幻觉杂音（如莫名其妙的日语/呓语）和廉价底噪。
3. **音乐从头硬铺**：好听的音乐往往前奏偏慢，直接从 `00:00` 铺到 `01:00` 导致视频播完了高潮还没进来。
4. **图表/字幕像低配 PPT**：纯矢量色块动画与实拍级 AI 画面割裂严重，字幕重叠或字体廉价。
5. **缺少“机器自检”闭环**：生成完直接拼接交付，没人逐帧看有没有 CG 穿帮、片尾有没有被音频截断。

本仓库沉淀了一套经过真实成片验证的**端到端工程规范、质检标准、Agent 闭环提示词与可直接运行的脚本**。

---

## 整体架构

```mermaid
flowchart TB
    A["选题与分镜剧本<br/>(节奏 / 旁白 / 镜头分工)"] --> B["视觉资产并行生产"]
    B --> B1["大场面 / 史诗运镜<br/>Colab L4/A100 · MiniMax H3"]
    B --> B2["高纹理特写 / 物理细节<br/>Colab A100 满血 Wan 2.2 14B / Veo"]
    B --> B3["信息图解 / 地图 / 片头落版<br/>Python + 实拍暗调底图 + 真实地理数据"]

    A --> C["音频工程独立制作"]
    C --> C1["Google Lyria 3.5 原声配乐<br/>RMS 能量曲线分析 + 跳过慢热前奏精剪"]
    C --> C2["高质感中文旁白<br/>edge-tts / 专业 TTS"]

    B1 & B2 & B3 --> D{"多轮视觉自检 Loop<br/>抽帧网格 + 多模态目视审片"}
    D -- "发现瑕疵/穿模/廉价感" --> B
    D -- "全镜头 100/100 通过" --> E["广播级音画封装"]

    C1 & C2 --> E
    E --> E1["100% 剔除 AI 视频原声<br/>sidechaincompress 闪避混音 + 48kHz"]
    E --> E2["宋体透明 PNG 字幕叠加<br/>防重叠时间轴钳位"]

    E1 & E2 --> F{"终版全片体检 Loop<br/>12 帧网格 + 片尾帧 + 响度/时长核验"}
    F -- "时长截断 / 响度失衡 / 字幕异常" --> E
    F -- "全部达标" --> G["最终交付<br/>本地成片 + Google Drive 持久化 + 关停 GPU"]
```

---

## 仓库目录导览

| 文件路径 | 用途说明 |
| :--- | :--- |
| `docs/SCRIPT_CRAFT.md` | **文案深度与去 AI 味指南（Stage -1）**：10:1 冰山史料深挖、事实并置洞察法、AI 空洞词拦截与 Loop 0 独立审稿规范 |
| `docs/ARCHITECTURE_AND_LOOP.md` | **生产架构与三层自检闭环（核心）**：听觉先导（Music-First）、视觉圣经（Keyframe→I2V）、并行淘汰赛抽卡与独立 Critic 审片官机制 |
| `docs/BEST_PRACTICES.md` | **核心方法论**：模型分工策略、画面审美红线、Lyria 3.5 配乐精剪逻辑、广电级混音参数与 Google Drive 持久化方案 |
| `docs/QC_CHECKLIST.md` | **100 分验收清单与避坑手册**：涵盖视觉穿帮、音频幻觉、片尾截断、采样率异常等真实翻车案例与修复标准 |
| `docs/AGENT_LOOP_PROMPT.md` | **全自动 Agent 编排提示词**：可直接复用给 AI Agent，要求它在无人干预下多轮自检返工，直到 100 分再交付 |
| `scripts/score_energy_splice.py` | **配乐高潮精剪脚本**：扫描音乐 RMS 能量曲线，自动跳过慢热前奏，等功率交叉淡化拼接高潮段与自然尾奏 |
| `scripts/broadcast_mix_and_mux.py` | **广播级音画封装脚本**：`sidechaincompress` 闪避混音 + `apad` 防截断 + `loudnorm` 48kHz + 防重叠宋体 PNG 字幕压制 |
| `scripts/visual_qc_grid.sh` | **一键终检脚本**：自动生成 12 帧 3×4 总览图、单独提取片尾落版帧，并输出 `ffprobe` 规格与 `volumedetect` 响度报告 |
| `notebooks/Colab_ComfyUI_GPU_AutoResume.ipynb` | **Colab GPU 一键续跑模板**：自动挂载 Google Drive 持久化模型权重与成片输出，支持 L4 / A100 / H100 |

---

## 快速开始

1. **云端算力准备**：将 `notebooks/Colab_ComfyUI_GPU_AutoResume.ipynb` 上传至 Google Colab，选择 **A100（追求极致画质）** 或 **L4（高性价比快速迭代）**，运行单元格自动挂载 Google Drive 并启动 ComfyUI。
2. **精剪配乐**：
   ```bash
   python3 scripts/score_energy_splice.py \
     --input /path/to/lyria_score.mp4 \
     --output /tmp/score_edited.wav \
     --seg-a 84.0,124.6 \
     --seg-b 145.0,177.0 \
     --crossfade 3.0
   ```
3. **广播级混音与封装**：参考 `scripts/broadcast_mix_and_mux.py` 合并无声视频轨、精剪配乐、旁白与防重叠字幕。
4. **全自动体检与视觉验收**：
   ```bash
   bash scripts/visual_qc_grid.sh /path/to/final_master.mp4 /tmp/qc_out
   ```
   将生成的 `qc_grid_3x4.jpg` 与 `qc_outro.png` 交给多模态模型（或人工终审）逐帧核对，确认 100 分后上传 Google Drive 并**务必断开删除 Colab 运行时**。
