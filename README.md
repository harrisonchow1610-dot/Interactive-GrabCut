# Interactive GrabCut Studio

### 交互式图像分割工作台

> Human-in-the-loop Image Segmentation for Precise Foreground Extraction.

## 1. 项目简介

Interactive GrabCut Studio 是一个基于 OpenCV GrabCut 算法开发的交互式图像分割系统。项目采用前后端分离架构，将传统图像分割算法与可视化交互操作相结合，实现从图像上传、矩形选区初始化、前景与背景标注、迭代优化到透明背景图像导出的完整处理流程。

系统以用户交互为核心，通过矩形选区提供初始分割区域，再利用前景画笔和背景画笔补充人工标注，引导 GrabCut 算法重新估计前景与背景区域。同时，系统提供迭代分析和蒙版后处理实验室，支持对分割结果进行进一步优化。

前端采用木质画板、纸张纹理和户外山水写生风格构建交互界面，提供项目管理、绘图工具、结果预览和文件导出等功能。

## 2. 核心功能

### 2.1 项目管理与首页

系统提供独立的封面主页，支持新建项目、打开项目和进入工作台。主页使用 HalftoneReveal 网点显影效果展示金毛犬图像，通过鼠标交互实现图像显影变化，并采用景深转场连接主页与工作台。

项目管理功能包括项目列表、项目选择、项目保存和打开，便于用户管理不同的图像分割任务。

### 2.2 交互式图像分割

系统支持 JPEG、PNG 和 WEBP 格式图像上传。上传后，用户可以在工作台中通过矩形选区确定目标对象的初始区域，系统调用 GrabCut 算法完成初始化分割。

完成初始化后，用户可以使用前景画笔标记需要保留的区域，使用背景画笔标记需要删除的区域。系统将这些人工标注转换为 GrabCut 所需的掩膜标签，并重新执行分割。

工作台提供矩形选区、前景画笔、背景画笔、橡皮擦、局部放大镜、画布平移和缩放等交互工具，同时支持操作撤销与重做。

### 2.3 迭代分析与参数调整

系统提供迭代次数调整功能，支持设置 1～20 次迭代，默认迭代次数为 5 次。

迭代分析模块记录不同轮次的分割表现，提供蒙版变化率、前景比例和处理耗时等指标，并通过蒙版预览和变化趋势图展示算法迭代过程。

用户可以根据分割结果调整迭代次数和画笔参数，观察不同设置对最终分割效果的影响。

### 2.4 蒙版优化实验室

蒙版优化实验室针对 GrabCut 输出的二值蒙版提供独立的后处理功能，支持以下操作：

- **孤立前景去除**：利用连通域分析识别并删除面积较小的独立前景区域。
- **内部孔洞填充**：识别前景内部的封闭背景区域，并根据面积阈值进行填充。
- **边缘平滑**：使用形态学开运算和闭运算改善蒙版边缘结构。
- **蒙版收缩与扩张**：通过腐蚀和膨胀操作调整前景区域的边界。
- **边缘羽化**：利用距离变换计算边缘透明度，生成平滑的 Alpha 通道。

实验室提供原始结果与优化结果对比、二值蒙版预览和透明背景预览。用户可以调整参数观察优化效果，再将满意的结果应用到工作台。

### 2.5 结果预览与导出

系统提供原始图像、分割蒙版和前景提取结果的多种预览方式。

最终结果采用 PNG 格式导出，通过 Alpha 通道保存透明背景，便于后续用于图像合成、设计和其他图像处理任务。

## 3. 技术架构

项目采用前后端分离架构，前端负责交互界面、图像绘制和结果展示，后端负责图像处理、GrabCut 分割和蒙版优化。

### 3.1 前端技术

- Vue 3：构建组件化用户界面。
- TypeScript：提供类型定义和静态类型检查。
- Vite：负责前端开发服务器和生产构建。
- CSS：实现工作台布局、视觉主题、动态光效和页面转场。
- WebGL 2：支持 HalftoneReveal 网点显影视觉效果。

### 3.2 后端技术

- Python：实现后端业务逻辑。
- FastAPI：提供 RESTful API 接口。
- OpenCV：实现 GrabCut 分割、形态学处理、连通域分析和距离变换。
- NumPy：完成图像矩阵和掩膜数据处理。
- Pillow：负责图像读取和格式验证。
- Pydantic：完成请求参数校验。

### 3.3 系统处理流程

```text
用户上传图像
      |
      v
前端创建分割任务
      |
      v
后端图像读取与验证
      |
      v
矩形选区初始化
      |
      v
GrabCut 初始分割
      |
      v
前景 / 背景人工标注
      |
      v
交互式蒙版修正
      |
      v
迭代分析与结果预览
      |
      v
蒙版后处理优化
      |
      v
应用优化结果
      |
      v
透明背景 PNG 导出
```

## 4. 项目目录结构

```text
Interactive-GrabCut/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── routes_sessions.py
│   │   │   └── routes_segment.py
│   │   │
│   │   ├── core/
│   │   │   ├── grabcut.py
│   │   │   ├── image_processor.py
│   │   │   └── mask_manager.py
│   │   │
│   │   ├── models/
│   │   │   └── session.py
│   │   │
│   │   ├── schemas/
│   │   │   ├── segmentation.py
│   │   │   └── session.py
│   │   │
│   │   ├── services/
│   │   │   ├── segmentation_service.py
│   │   │   └── session_service.py
│   │   │
│   │   ├── utils/
│   │   │   └── image_io.py
│   │   │
│   │   ├── config.py
│   │   ├── main.py
│   │   └── mask_postprocess.py
│   │
│   ├── tests/
│   ├── requirements.txt
│   └── run.py
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── api/
│   │   ├── assets/
│   │   │   ├── home/
│   │   │   ├── styles/
│   │   │   └── textures/
│   │   │
│   │   ├── components/
│   │   │   ├── background/
│   │   │   ├── canvas/
│   │   │   ├── common/
│   │   │   ├── home/
│   │   │   ├── layout/
│   │   │   ├── preview/
│   │   │   ├── settings/
│   │   │   └── tools/
│   │   │
│   │   ├── composables/
│   │   ├── types/
│   │   ├── views/
│   │   │   ├── HomePage.vue
│   │   │   └── Workbench.vue
│   │   │
│   │   ├── App.vue
│   │   ├── main.ts
│   │   └── style.css
│   │
│   ├── package.json
│   └── vite.config.ts
│
├── data/
│   └── samples/
│
├── docs/
│
└── README.md
```

### 主要模块说明

| 模块 | 主要职责 |
|---|---|
| backend/app/core | GrabCut 算法、蒙版管理和图像处理 |
| backend/app/api | 图像任务与分割接口 |
| backend/app/services | 分割业务流程和任务生命周期管理 |
| backend/app/schemas | 请求参数和响应数据结构 |
| backend/app/models | 分割任务的数据模型 |
| backend/app/utils | 图像读取、验证和编码 |
| backend/app/mask_postprocess.py | 蒙版后处理算法及接口 |
| frontend/src/api | 前后端通信 |
| frontend/src/components/canvas | 图像画布和绘制交互 |
| frontend/src/components/settings | 参数设置、迭代分析和蒙版优化 |
| frontend/src/components/home | 首页、项目创建和项目列表 |
| frontend/src/components/background | 工作台动态背景 |
| frontend/src/composables | 项目文件和项目库管理逻辑 |
| frontend/src/views | 首页和工作台页面 |

## 5. 环境配置与安装

### 5.1 环境要求

| 环境 | 要求 |
|---|---|
| 操作系统 | Windows 10 / 11 |
| Python | Python 3.12 开发环境 |
| Node.js | 安装 Node.js 和 npm |
| 前端框架 | Vue 3 + TypeScript |
| 后端框架 | FastAPI |
| 图像处理 | OpenCV + NumPy |

### 5.2 后端环境配置

在项目根目录打开 PowerShell，创建并激活 Python 虚拟环境：

```powershell
python -m venv .venv

.\.venv\Scripts\Activate.ps1
```

安装后端依赖：

```powershell
pip install -r .\backend\requirements.txt
```

### 5.3 前端环境配置

打开新的 PowerShell 窗口，进入前端目录：

```powershell
cd D:\Users\19685\Desktop\Interactive-GrabCut\frontend
```

安装依赖：

```powershell
npm.cmd install
```

## 6. 项目启动

项目需要分别启动后端和前端服务。

### 6.1 启动后端

在第一个 PowerShell 窗口中执行：

```powershell
cd D:\Users\19685\Desktop\Interactive-GrabCut

.\.venv\Scripts\Activate.ps1

cd backend

python run.py
```

后端默认运行地址：

```text
http://127.0.0.1:8000
```

FastAPI 接口文档：

```text
http://127.0.0.1:8000/docs
```

### 6.2 启动前端

在第二个 PowerShell 窗口中执行：

```powershell
cd D:\Users\19685\Desktop\Interactive-GrabCut\frontend

npm.cmd run dev
```

前端默认开发地址：

```text
http://localhost:5173
```

前后端服务均启动后，即可通过浏览器访问系统。

## 7. 算法原理

### 7.1 GrabCut 初始化分割

GrabCut 是一种基于图割优化的交互式图像分割算法，通过前景和背景的高斯混合模型（GMM）描述颜色分布，并结合图像像素之间的关系构建能量函数。

算法主要考虑数据项和边界平滑项：

\[
E(\alpha,k,\theta,z)
=
U(\alpha,k,\theta,z)
+
V(\alpha,z)
\]

其中，数据项用于描述像素与前景、背景颜色模型的匹配程度，平滑项用于约束相邻像素之间的标签差异。

系统首先使用矩形选区初始化分割。矩形外区域被确定为背景，矩形内区域作为可能前景，随后调用 OpenCV 的 `cv2.grabCut()`，采用 `GC_INIT_WITH_RECT` 模式执行初始化。

### 7.2 交互式分割修正

初始化完成后，用户通过前景和背景画笔补充人工标注。

系统将标注转换为 GrabCut 的四类掩膜标签：

| 标签 | 含义 |
|---|---|
| GC_BGD | 确定背景 |
| GC_FGD | 确定前景 |
| GC_PR_BGD | 可能背景 |
| GC_PR_FGD | 可能前景 |

矩形外区域初始化为确定背景，矩形内区域初始化为可能前景，用户标注覆盖对应区域的标签。

随后使用 `GC_INIT_WITH_MASK` 模式执行交互式分割，得到更新后的前景掩膜。

### 7.3 蒙版后处理

系统在 GrabCut 输出的二值蒙版上进一步执行图像形态学处理。

孤立区域去除和孔洞填充通过连通域分析实现；边缘平滑通过形态学开闭运算实现；蒙版收缩与扩张分别使用腐蚀和膨胀操作。

边缘羽化采用距离变换计算像素到前景、背景边界的距离，并将距离映射为 Alpha 透明度：

\[
\alpha(x,y)
=
255\cdot
\operatorname{clip}
\left(
0.5+\frac{d_{\mathrm{in}}-d_{\mathrm{out}}}{2f},
0,1
\right)
\]

其中，\(d_{\mathrm{in}}\) 和 \(d_{\mathrm{out}}\) 分别表示像素到前景内部和外部区域的距离，\(f\) 为羽化参数。

最终将优化后的透明度写入原图 Alpha 通道，生成透明背景 PNG 图像。

## 8. 主要 API 接口

后端统一使用 `/api/v1` 作为 API 前缀。

| 请求方式 | 接口 | 功能 |
|---|---|---|
| GET | `/api/v1/health` | 后端健康检查 |
| POST | `/api/v1/sessions` | 上传图像并创建任务 |
| GET | `/api/v1/sessions/{id}` | 获取任务信息 |
| GET | `/api/v1/sessions/{id}/image` | 获取原始图像 |
| DELETE | `/api/v1/sessions/{id}` | 删除分割任务 |
| POST | `/api/v1/sessions/{id}/initialize` | 执行初始化分割 |
| PUT | `/api/v1/sessions/{id}/refine` | 执行交互式分割修正 |
| GET | `/api/v1/sessions/{id}/mask` | 获取二值分割蒙版 |
| GET | `/api/v1/sessions/{id}/result` | 获取透明背景结果 |
| POST | `/api/v1/mask-postprocess` | 执行蒙版后处理 |

### 蒙版后处理参数

| 参数 | 含义 | 取值范围 |
|---|---|---|
| min_area | 删除小面积独立前景区域 | 0～10000 |
| max_hole | 填充小面积内部孔洞 | 0～10000 |
| smooth | 形态学平滑半径 | 0～12 |
| shift | 蒙版收缩或扩张 | -20～20 |
| feather | 边缘羽化宽度 | 0～20 |

具体接口请求格式和响应结构可以通过 FastAPI 自动生成的 Swagger 文档查看。

## 9. 测试与构建

### 9.1 后端测试

进入后端目录：

```powershell
cd backend
```

执行：

```powershell
python -m pytest -q
```

### 9.2 前端生产构建

进入前端目录：

```powershell
cd frontend
```

执行：

```powershell
npm.cmd run build
```

构建成功后，生产文件生成在：

```text
frontend/dist/
```

### 9.3 当前测试记录

本轮开发环境已完成以下验证：

| 测试项目 | 测试结果 |
|---|---|
| 后端自动化测试 | 10 passed |
| 前端 TypeScript 类型检查 | 通过 |
| Vite 生产构建 | 通过 |
| 前端模块转换 | 2291 modules |
| 生产构建耗时 | 730 ms |

后端测试存在一条 Starlette TestClient 与 httpx 相关的弃用警告，不影响本次测试通过结果。

## 10. 系统运行说明

后端分割任务采用内存会话管理方式。单个任务默认在 2 小时无活动后清理，最多同时维护 5 个分割任务。后端服务重启后，内存中的分割会话会被清空。

图像上传支持 JPEG、PNG 和 WEBP 格式，单张图像文件大小上限为 20 MB，图像像素数量上限为 2000 万。

蒙版后处理接口独立处理原始图像和二值蒙版，支持最大 2000 万像素的图像，单个上传 PNG 文件大小上限为 96 MB。

项目开发和运行过程中，建议保留 `backend/requirements.txt`、`frontend/package.json` 和 `frontend/package-lock.json`，以便重新配置运行环境。`.venv`、`node_modules` 和 `dist` 属于本地环境或构建产物，不需要作为源码提交。

---

**Interactive GrabCut Studio**

*From interactive annotation to refined foreground extraction.*