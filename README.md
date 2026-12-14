# Multi-Sensor Handheld SLAM Data Collector (`A / 03 LW · v3`)

**多传感器 SLAM 手持数据采集器结构设计与开源制造包**

<p align="center">
  <img src="media/v3_turntable_360.gif" alt="A / 03 LW 360-degree Turntable Showcase" width="100%" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Version-v3%20(A%20%2F%2003%20LW)-0ea5e9?style=flat-square" alt="Version v3" />
  <img src="https://img.shields.io/badge/Total%20Mass-2.69%20kg%20(PA12--CF)-10b981?style=flat-square" alt="Mass 2.69 kg" />
  <img src="https://img.shields.io/badge/Sensor%20Bridge-CNC%206061--T6-64748b?style=flat-square" alt="CNC 6061-T6" />
  <img src="https://img.shields.io/badge/FOV%20Overlap-100%25%20Hemisphere-f97316?style=flat-square" alt="FOV Overlap 100%" />
  <img src="https://img.shields.io/badge/BVH%20Collisions-0%20%2F%2013%2C366%20pairs-22c55e?style=flat-square" alt="Zero Collisions" />
  <img src="https://img.shields.io/badge/License-MIT-3b82f6?style=flat-square" alt="MIT License" />
</p>

---

## Overview / 项目简介

`slam-handheld-collector` (`A / 03 LW · v3`) is a lightweight, rigid, production-ready mechanical design for a handheld multi-sensor SLAM data collection rig integrating a **45°-pitched 360°×90° hemispherical LiDAR**, a **0° global-shutter monocular camera**, a **hardware time-synchronization board with IMU**, an **onboard Jetson Orin Nano compute unit**, a **10.1" tilted field monitor**, and a **high-capacity modular Li-ion battery pack**.

本项目是一套已完成全套几何碰撞校验、视场重叠验证、工具可达性核验与加工级导出的手持多传感器 SLAM 采集器结构方案，核心设计目标为：**刚性外参稳定、雷达与相机最大视场重叠、零穿模免干涉、轻量化人机重心、严格电压防呆与可复制制造**。

### Studio PBR Material Showcase / 影棚级 PBR 材质展示

<p align="center">
  <img src="media/v3_pbr_material_showcase.png" alt="Studio PBR Material Showcase" width="100%" />
</p>

<table>
  <tr>
    <td width="50%"><img src="media/v3_pbr_studio_light_hero.png" alt="Light Studio Hero" width="100%" /><br/><sub><b>Light Studio Front-Right 3/4</b> — CNC 6061-T6 bridge + 26-window PA12-CF lattice deck</sub></td>
    <td width="50%"><img src="media/v3_pbr_studio_dark_hero.png" alt="Dark Titanium Studio Hero" width="100%" /><br/><sub><b>Dark Titanium Flagship Hero</b> — Low-CoG horizontal deck &amp; brushed titanium bezel</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="media/v3_pbr_operator_back_3q.png" alt="Operator Side View" width="100%" /><br/><sub><b>Operator Side 3/4</b> — 10.1" display, 4-LED SOC window, red 24V collar &amp; teal 12V lock</sub></td>
    <td width="50%"><img src="media/v3_pbr_macro_cnc_bridge.png" alt="CNC Bridge Macro" width="100%" /><br/><sub><b>CNC 6061-T6 Bridge Macro</b> — Pocketed aluminum datum, 6 mm AR lens &amp; Airy dome</sub></td>
  </tr>
</table>

---

## Verified Engineering Metrics / 核心工程实测指标

| Metric / 指标 | v3 (`A / 03 LW`) Value | Verification Method / 验证方式 |
| :--- | :--- | :--- |
| **Overall Envelope / 整机包络** | `318.0 × 258.1 × 255.8 mm` | Blender &amp; FreeCAD assembly bounding audit |
| **Estimated Total Mass / 整机估重** | **`2,687.8 g`** (100% solid PA12-CF) / `~2.58 kg` (40% infill) | `-488.1 g` (`-44.6%` custom structure mass vs. v2) |
| **Custom Structural Mass / 自制结构件净重** | **`619.3 g`** (CNC aluminum `174.8 g` + PA12-CF `304.9 g` + functional/TPU `139.6 g`) | FreeCAD B-Rep solid volume × material density |
| **Center of Gravity / 整机重心 (甲板系)** | `(-2.45, -2.11, +1.76) mm` | Balanced between dual grips &amp; bottom 1/4"-20 tripod axis |
| **Assembly Interference / 总装穿透审计** | **`0 / 13,366 pairs`** across 164 objects | Exact mesh BVH intersection sweep (`docs/v3_collision_and_fov_audit.json`) |
| **Fastener Tool Access / 紧固件拆装可达** | **`39 / 39` passed** | Straight hex-key clearance cylinder audit |
| **CNC Bridge STEP Gauges / 铝桥架实体量规** | **`25 / 25` passed (`0.0 mm³`)** | FreeCAD OpenCASCADE boolean interference check |
| **Geometric FOV Overlap / 雷达-相机视场重叠** | **`100%`** continuous hemisphere at `0.5 m / 1 m / 2 m / far field` | 504,873-ray geometric check; min margin `18.18 mm` (Airy) / `12.41 mm` (Cam) |

<table>
  <tr>
    <td width="50%"><img src="media/v3_ortho_side_fov_overlap.png" alt="Side FOV Overlap" width="100%" /><br/><sub><b>FOV Clearance &amp; Overlap</b> — Airy 45° + Camera 0° co-mounted rigid datum</sub></td>
    <td width="50%"><img src="media/v3_exploded_assembly.png" alt="Exploded Assembly" width="100%" /><br/><sub><b>Exploded Mechanical Architecture</b> — Modular deck, CNC bridge, cradle &amp; vented shroud</sub></td>
  </tr>
</table>

---

## Hardware Architecture & Electrical Poka-Yoke / 硬件清单与电气防呆

| Subsystem / 子系统 | Model / 型号 | Key Dimensions &amp; Mounting / 尺寸与安装基准 | Power Rail / 供电轨 |
| :--- | :--- | :--- | :--- |
| **3D LiDAR / 激光雷达** | RoboSense Airy | Real CAD body `Ø60.0 × 63.0 mm`, `3×M3 @ Ø55.0 mm`, 45° forward pitch | `12V OUT` (supports `9–32 V DC`, `< 8 W`) |
| **Monocular Camera / 单目相机** | Hikrobot MV-CS020-10UM/UC + MVL-HF0624M-10MP (6 mm C-mount) | Body `29.0 × 29.0 × 48.9 mm` (`4×M2 12×22 mm`), Lens `Ø29.8 × 40.9 mm`, 0° horizontal | USB 3.0 + 6-pin PWM trigger |
| **Time Synchronizer / 时间同步板** | [InfiniteSenseLab/SimpleSensorSync](https://github.com/InfiniteSenseLab/SimpleSensorSync) V4 | `73.0 × 50.0 × 18.1 mm`, built-in IMU (Camera PWM + LiDAR PPS/NMEA + Host PTP/USB) | `5V USB` |
| **Onboard Compute / 板载计算单元** | NVIDIA Jetson Orin Nano Developer Kit | `100 × 79 × 21 mm`, vented dual-tier shroud + internal DP→HDMI 90° cable channel | **`12V OUT` ONLY** (`9–20 V` DC barrel; optional `24V→19V` buck bay `P22/P23`) |
| **Field Display / 便携显示屏** | JOHNWILL 10.1" Portable Monitor | `230 × 152 × 15 mm`, 55° ergonomic tilt, side recessed HDMI/Type-C protective guards | `5V USB` |
| **Battery Pack / 电池组** | Boxed Li-ion Battery Pack | `158 × 47 × 83 mm`, rear end-face exposed for rocker switch, 4-LED SOC &amp; 24V charge port | `5V USB` / `12V OUT` / `24V IN-OUT` |

> [!CAUTION]
> **CRITICAL ELECTRICAL SAFETY / 强制电压防呆红线**
> - **NVIDIA Jetson Orin Nano Developer Kit (`9–20 V DC` barrel input) MUST NEVER be connected directly to the battery `24V IN/OUT` port.**
> - Power Orin Nano exclusively from **`12V OUT`** (secured inside the rear protective hood `P14`) or via an installed **`24V → 19V` DC-DC buck converter** in the reserved module bay (`P22/P23`).
> - The battery `24V IN/OUT` port is physically collared with the anodized crimson warning ring (`P03`) and reserved strictly for charging or verified `9–32 V` loads.

> [!NOTE]
> **Third-Party Vendor CAD Exclusion / 第三方厂商原件说明**
> To respect vendor redistribution terms and keep this repository lightweight, proprietary vendor CAD files (`LiDAR-airy.STEP`, `MV-CS020-10UMUC.stp`, and `SimpleSensorSync` `SYNC_V4.step`) are intentionally excluded. All custom mounting interfaces, clearances, and `P01–P27` parts were modeled directly against measured CAD datums. Download `SYNC_V4.step` from [InfiniteSenseLab/SimpleSensorSync](https://github.com/InfiniteSenseLab/SimpleSensorSync) and official LiDAR/camera STEP models from RoboSense / Hikrobot if you wish to regenerate the full Blender scene from scratch.

---

## Manufacturing Release Kit (`27 SKUs · 41 Pieces · 54 STEP + STL Files`)

<p align="center">
  <img src="media/v3_manufacturing_kit_overview.png" alt="v3 Manufacturing Kit Overview" width="100%" />
</p>

All 27 custom parts in [`cad/v3_release/`](cad/v3_release/) are exported as single-solid valid **`.STEP`** (OpenCASCADE B-Rep) and 100% watertight manifold **`.STL`** files, indexed with dimensions, masses, and checksums in [`cad/v3_release/release_manifest_v3.json`](cad/v3_release/release_manifest_v3.json).

| Process Bucket / 制造工艺分组 | Directory / 目录 | SKUs &amp; Qty / 件号与数量 | Recommended Material &amp; Process / 推荐材质与工艺 |
| :--- | :--- | :--- | :--- |
| **01 · CNC Aluminum** | [`cad/v3_release/01_cnc_aluminum/`](cad/v3_release/01_cnc_aluminum/) | `P01–P03` (3 pcs, `174.8 g`) | **6061-T6 CNC** (bead-blast + clear anodize for `P01/P02`; crimson red anodize for `P03` 24V warning collar) |
| **02 · Structural 3D Print** | [`cad/v3_release/02_3d_print_pa12_cf/`](cad/v3_release/02_3d_print_pa12_cf/) | `P04–P12` (14 pcs, `304.9 g`) | **SLS PA12-CF** (or ≥320 mm FDM PA12-CF / PETG-CF; `P04` lattice deck spans `318 × 208 × 6 mm`) |
| **03 · Functional &amp; TPU Print** | [`cad/v3_release/03_3d_print_functional_and_tpu/`](cad/v3_release/03_3d_print_functional_and_tpu/) | `P13–P27` (24 pcs, `139.6 g`) | **PETG / PA12** (`P13–P24`) &amp; **TPU 95A** (`P25–P27` grip feet &amp; battery vibration pads); all fit standard `256 × 256 mm` desktop printers |

### Pre-Production Verification Gates / 投产前必核闸门

> [!IMPORTANT]
> Before sending `P04_deck_lattice_v3` to SLS/FDM production and before first power-on, complete Gates **G1–G4** detailed in the assembly manual:
> 1. **G1 (Power Bench Test)**: Verify battery `12V OUT` center-positive polarity and continuous current capacity (`≥ 3.5 A` for Orin Nano + Airy; install optional `24V→19V` buck in `P22/P23` if `12V OUT` is `< 3.5 A`).
> 2. **G2 (Orin Nano Mounting Holes)**: Caliper-check your physical Orin Nano carrier board 4-hole mounting coordinates against `P04_deck_lattice_v3` prior to final deck fabrication.
> 3. **G3 (Display &amp; Battery Side Clearances)**: Confirm side HDMI/Type-C plug boot clearances and battery terminal alignment.
> 4. **G4 (Dry-Fit &amp; Optical Calibration)**: Dry-fit `P01` CNC bridge with dowel pins (`Ø3 × 10 mm`) and perform LiDAR-camera extrinsic calibration after torqueing fasteners.

---

## Documentation & Guides / 详细工程文档

- **Manufacturing BOM, Fasteners &amp; Print/CNC Guide / 制造清单、标准件采购表与工艺指南**: [`docs/phase3_manufacturing_bom_and_print_guide_v3.md`](docs/phase3_manufacturing_bom_and_print_guide_v3.md)
- **8-Stage Bench Assembly SOP &amp; Electrical Poka-Yoke / 八阶段总装作业书与电气防呆手册**: [`docs/phase3_assembly_and_wiring_poka_yoke_v3.md`](docs/phase3_assembly_and_wiring_poka_yoke_v3.md)
- **v3 Lightweighting &amp; Design Audit Report / 轻量化迭代与自检报告**: [`docs/phase2_v3_lightweight_report.md`](docs/phase2_v3_lightweight_report.md)
- **Machine-Readable Audit Logs / 结构碰撞与视场审计数据**: [`docs/v3_collision_and_fov_audit.json`](docs/v3_collision_and_fov_audit.json) · [`docs/bridge_gauge_results.json`](docs/bridge_gauge_results.json)

---

## Repository Structure / 仓库目录

```text
slam-handheld-collector/
├── README.md
├── LICENSE
├── cad/
│   └── v3_release/
│       ├── release_manifest_v3.json
│       ├── 01_cnc_aluminum/                  # P01–P03 (STEP + STL)
│       ├── 02_3d_print_pa12_cf/              # P04–P12 (STEP + STL)
│       └── 03_3d_print_functional_and_tpu/   # P13–P27 (STEP + STL)
├── blender/
│   ├── slam_collector_v3.blend               # Verified v3 assembly (164 objects)
│   └── scripts/                              # FreeCAD parametric builders, BVH/FOV audit & Cycles PBR/360 render scripts
├── docs/
│   ├── phase3_manufacturing_bom_and_print_guide_v3.md
│   ├── phase3_assembly_and_wiring_poka_yoke_v3.md
│   ├── phase2_v3_lightweight_report.md
│   ├── v3_collision_and_fov_audit.json
│   ├── bridge_dimensions.json
│   └── bridge_gauge_results.json
└── media/
    ├── v3_turntable_360.gif                  # 360° turntable showcase GIF (embedded above)
    ├── v3_pbr_material_showcase.png          # 2×2 studio PBR material showcase
    ├── v3_pbr_studio_light_hero.png
    ├── v3_pbr_studio_dark_hero.png
    ├── v3_pbr_operator_back_3q.png
    ├── v3_pbr_macro_cnc_bridge.png
    ├── v3_manufacturing_kit_overview.png
    ├── v3_exploded_assembly.png
    ├── v3_ortho_side_fov_overlap.png
    └── v3_turntable_6angle_preview.png
```

<details>
<summary><b>360° Six-Angle Studio Overview / 六方位全景布光校验图</b></summary>
<br/>
<img src="media/v3_turntable_6angle_preview.png" alt="Six-Angle 360 Overview" width="100%" />
</details>

---

## License

Released under the [MIT License](LICENSE).
