# 筛选淘汰记录

duet 按用户 2026-12-27 的要求记录，两批都筛完后由用户统一看。被淘汰的来源仍在 `data_intake/pending/`，可以随时改为留用。

共 472 个：第一批 C051–C300 淘汰 102 个，第二批 C301–C720 淘汰 370 个。

第二批的判断方式：都打开看过默认画面，但看的是缩略图，再加自动统计（节点数、动画、外部文件是否打得开）；绝大多数没有读源码，也没有点过交互。

- [第一批](#第一批-c051c300)
- [第二批](#第二批-c301c720)

## 第二批里最接近留用的

时间有限时可以先看这几个。

| 编号 | 名称 | 没留的原因 |
|---|---|---|
| C317 | 日落草原 | 纯 CSS 整幅风景，画面很好；第一遍云端没画出来而误淘汰，重拍后才看到。渲染很慢，约半分钟一张。 |
| C658 | 房间里的老电视 | 很有立体感，但砖墙、地板、木纹五张贴图都在一个打不开的网站上，云端只剩白墙，不是作者原来的画面。 |
| C455 | 霓虹三维客厅 | 画面很强，但是别人作品的转发副本，不是原作者发布；电视和两张海报是马里奥、生化危机的外部图片，真实品牌内容。 |
| C698 | 寿司店回转台 | 和已收的几张室内插画相比层次平，盘子和窗格重复多；原本备选，做好后换下。 |
| C440 | 遮阳棚咖啡店 | 画面完整，但是带描边的扁平插画，没有立体和光影，考查点少。 |
| C465 | PS4 手柄 | 画得细，但完整复刻索尼手柄并带 PS 标志，真实品牌是画面主体。 |
| C695 | 三维发光键盘 | 键盘是重复方块，难点单一；三维键盘已有 case-253，题材重复；容器还带一圈调试白框。 |
| C630 | 合成波夜景 | 星星随机生成，标题字体在云端打不开，换字体后画面不同；大字是主体。 |
| C622 | 黄色唱片机 | 画面不错，但唱盘、旋钮都平，屏幕内容要音频；唱片机已有 case-314。 |
| C368 | 夜景螺旋灯塔 | 画面精细，但夜色、光束、远山、水面的构图和 case-254 基本相同，题材重复；灯塔已有 3 个案例。 |
| C674 | 扁平厨房 | 平面描边插画，柜门抽屉重复，没有立体和光影。 |

## 第一批 C051–C300

### C052 立纸舞台、树与人物分层

线框地面加 4 个 emoji，画面过于简单。

[来源](https://codepen.io/morchard/pen/QWgLZvR)｜C051–C055 筛选｜截图从左到右：默认画面

![C052](images/C052.jpg)

### C057 书页汽车、点击拆层

轮廓是不规则手绘曲线，难以用文字交代；默认画面层次少，点击拆层后部件散乱。

[来源](https://codepen.io/cmer41k/pen/XLEPwg)｜第一轮 C056–C065｜截图从左到右：默认画面、点击后

![C057](images/C057.jpg)

### C061 等轴时间轴、倾转标注

主体只有一条细进度条，内容少；价值在悬停倾转动画；图标和字体的外链文件已失效。

[来源](https://codepen.io/scootman/pen/wrNdYP)｜第一轮 C056–C065｜截图从左到右：默认画面、指针悬停

![C061](images/C061.jpg)

### C066 等轴房、门窗镂空

贴图（门、窗、屋顶瓦片）全部依赖三个外部图片网站，云端打不开；没有贴图时屋顶显示错乱，视角还要靠另一个作品的外链脚本拖动。

[来源](https://codepen.io/ilupi/pen/vYEjBWZ)｜第二轮 C066–C075｜截图从左到右：默认画面

![C066](images/C066.jpg)

### C067 循环剪纸、刀刃交错

价值在剪刀剪纸的循环动画；单帧只有剪刀和几个三角形，内容太少。

[来源](https://codepen.io/n3pu/pen/PQzBKv)｜第二轮 C066–C075｜截图从左到右：动画中的一帧、动画中的另一帧

![C067](images/C067.jpg)

### C072 拖动字标、跨界分色

价值在拖动文字；静止时只有一行字和左右两块渐变底，没有空间和遮挡关系。

[来源](https://codepen.io/wpgmb/pen/bNwGXRx)｜第二轮 C066–C075｜截图从左到右：默认画面

![C072](images/C072.jpg)

### C073 人像错位拼贴、标题盖压

画面几乎全靠 4 张外链人像照片，代码只负责摆放；用文字无法让模型还原照片。

[来源](https://codepen.io/brianacamp/pen/gObzQOz)｜第二轮 C066–C075｜截图从左到右：默认画面

![C073](images/C073.jpg)

### C074 等轴语音拓扑、平台压线

约 250KB 的矢量插画，人物和设备细节过多，需求文字无法交代清楚；还有 26 段循环动画。

[来源](https://codepen.io/designerniraj/pen/pBvjwB)｜第二轮 C066–C075｜截图从左到右：动画中的一帧、动画中的另一帧

![C074](images/C074.jpg)

### C077 原子轨迹、交叉缺口

只是一个 300px 的原子图标加警告角标，内容过于简单；背景依赖外部的随机照片接口，每次都不同。

[来源](https://codepen.io/markchitty/pen/RwrOzrB)｜第三轮 C076–C085｜截图从左到右：默认画面

![C077](images/C077.jpg)

### C088 液态玻璃、局部折射

价值在拖动镜片看实时折射，依赖脚本生成纹理和一组滑杆；静止时只有一行字和参数面板。

[来源](https://codepen.io/mr-tipton/pen/YPqGgxa)｜第四轮 C086–C095｜截图从左到右：默认画面

![C088](images/C088.jpg)

### C089 立体丝带画笔、拖画叠压

是一块空白画板，要用鼠标拖画才有丝带；没有可固定的默认画面。

[来源](https://codepen.io/osublake/pen/PZyymg)｜第四轮 C086–C095｜截图从左到右：默认画面（空白）

![C089](images/C089.jpg)

### C091 任务依赖图／折线汇入

完整的任务管理应用，靠大量脚本驱动拖拽、连线和弹窗；没有空间、遮挡或光影难点。

[来源](https://codepen.io/JJ-W/pen/bNgvEEY)｜第四轮 C086–C095｜截图从左到右：默认画面

![C091](images/C091.jpg)

### C092 拍立得叠放／拖动露出

六张拍立得的内容全是外链照片，云端打不开；位置和角度每次随机，价值在拖动和点开。

[来源](https://codepen.io/Jopzik/pen/OJOvXvN)｜第四轮 C086–C095｜截图从左到右：默认画面

![C092](images/C092.jpg)

### C095 白色标题／横跨人像

主体是一张外链照片加一段文字的入场动画，静止画面过于简单，也依赖外部图片。

[来源](https://codepen.io/john-phonk/pen/GRxegPG)｜第四轮 C086–C095｜截图从左到右：入场后的画面

![C095](images/C095.jpg)

### C096 指标卡堆叠／滚动揭露

主体是滚动时逐张揭开的指标卡；静止时只有一叠卡片和大段占位文字，图形难点很少。

[来源](https://codepen.io/pankaj_c/pen/vEGjYwd)｜第五轮 C096–C105｜截图从左到右：整页

![C096](images/C096.jpg)

### C098 斜叠扑克牌／点击翻立

价值在卡片点击后的三维翻立动画；默认画面只是几张叠放的白卡，展开后也过于简单。

[来源](https://codepen.io/rfenik/pen/QbbryG)｜第五轮 C096–C105｜截图从左到右：默认画面、点击后

![C098](images/C098.jpg)

### C099 流程箭头／三角端头咬合

只有三个箭头形步骤条，过于简单。

[来源](https://codepen.io/ronanmccoy/pen/RjvbqY)｜第五轮 C096–C105｜截图从左到右：默认画面

![C099](images/C099.jpg)

### C100 办公室平面／座位选择

选座工具的平面示意图，扁平、部件重复，没有空间、遮挡或光影难点；价值在缩放、拖动和选座。

[来源](https://codepen.io/2Mogs/pen/rNpOORQ)｜第五轮 C096–C105｜截图从左到右：默认画面

![C100](images/C100.jpg)

### C101 建筑平面／房态着色

从工程软件导出的平面图，约 6 万字符坐标，标注重叠难以辨认；扁平，没有空间或光影难点。

[来源](https://codepen.io/Art2B/pen/zLRpoO)｜第五轮 C096–C105｜截图从左到右：默认画面

![C101](images/C101.jpg)

### C105 沙堡剖面／分层菜单

整页约 5000px 高，绝大部分是菜单文字和表格；图形只有一张平面的沙堡立面图。

[来源](https://codepen.io/fyildiz1974/pen/emBzKep)｜第五轮 C096–C105｜截图从左到右：整页

![C105](images/C105.jpg)

### C107 灰模户型／家具排布

家具全是灰色方块的平面图，扁平、部件单一，没有空间或光影难点；同类中 C106 细节更好，已保留。

[来源](https://codepen.io/potch/pen/jENPaEM)｜第六轮 C106–C115｜截图从左到右：默认画面

![C107](images/C107.jpg)

### C108 房屋组装／分段剖面

房屋画面靠 GSAP 的描线、变形付费插件生成，离开 CodePen 打开时页面变空白；屏蔽插件后只剩一片屋顶，做不出可靠的 GT。价值也在拖动进度条看变形。

[来源](https://codepen.io/waterfallmedia/pen/GrBjQB)｜第六轮 C106–C115｜截图从左到右：屏蔽插件后的画面

![C108](images/C108.jpg)

### C109 办公室俯视／房间分隔

办公室平面图，扁平，椅子重复，没有空间或光影难点；价值在缩放、拖动和悬停看尺寸。

[来源](https://codepen.io/ysuthar/pen/MWWKEGy)｜第六轮 C106–C115｜截图从左到右：默认画面

![C109](images/C109.jpg)

### C111 街机杂志／斜裁大图

杂志长页的画面靠五六张外链照片撑起来，其余是排版文字。

[来源](https://codepen.io/ales_codes/pen/KKWONwe)｜第六轮 C106–C115｜截图从左到右：默认画面

![C111](images/C111.jpg)

### C113 深海珊瑚／前后剪影

五层珊瑚全是外链图片，云端打不开；价值在滚动视差。

[来源](https://codepen.io/cee-r/pen/pLRwbb)｜第六轮 C106–C115｜截图从左到右：默认画面（图片未加载）

![C113](images/C113.jpg)

### C116 双轨地图／站点引线

一条线路加几个站点圆圈，扁平且过于简单；价值在点站点切换文字的动画，依赖两个外链脚本库。

[来源](https://codepen.io/jywahu/pen/rzgwKG)｜第七轮 C116–C125｜截图从左到右：默认画面

![C116](images/C116.jpg)

### C117 地铁线网／俯视斜视

线路走向是真实地铁图，几十条折线的坐标无法在需求里讲清；价值在列车沿线移动的动画。

[来源](https://codepen.io/mike-schultz/pen/Xgeapr)｜第七轮 C116–C125｜截图从左到右：默认画面

![C117](images/C117.jpg)

### C118 道路环岛／路口交汇

背景和车辆图片全是外链，云端打不开，页面宽三万像素，价值在车辆行驶动画。

[来源](https://codepen.io/Alexandr_T/pen/QWpwWLE)｜第七轮 C116–C125｜截图从左到右：默认画面（图片未加载）

![C118](images/C118.jpg)

### C119 七巧板／拼片接合

七巧板静止时只有七个平面色块，过于简单；价值在拖动和旋转拼图。

[来源](https://codepen.io/AnanthAkr/pen/bJKGda)｜第七轮 C116–C125｜截图从左到右：默认画面

![C119](images/C119.jpg)

### C120 山洪流域／地形剖面

山洪模拟应用，画面由近三万字符的画布脚本逐帧绘制，价值在动画和播放控制。

[来源](https://codepen.io/Eric-Hackathorn/pen/ZYpyNWd)｜第七轮 C116–C125｜截图从左到右：默认画面

![C120](images/C120.jpg)

### C122 诗卡叠放／逐层换封

三张诗歌卡片的配图是外链照片，云端打不开；去掉照片后只剩叠放的文字卡。

[来源](https://codepen.io/cbolson/pen/mydYrKg)｜第七轮 C116–C125｜截图从左到右：默认画面（图片未加载）

![C122](images/C122.jpg)

### C123 答题卡堆叠／逐张换层

答题卡应用界面，叠层只露出底边几条色带；价值在答题流程和翻卡动画。

[来源](https://codepen.io/daniel-mu-oz/pen/jOojzbE)｜第七轮 C116–C125｜截图从左到右：默认画面

![C123](images/C123.jpg)

### C126 滚动拼图／分片合拢

价值在滚动时碎片合拢；图案来自一张外链图片，无法在需求里描述清楚。

[来源](https://codepen.io/pouretrebelle/pen/NWNOLPN)｜第八轮 C126–C135｜截图从左到右：打开时、滚动到底

![C126](images/C126.jpg)

### C128 多段机械臂／逐级连杆

四块关节演示面板，图形只是三节圆角短条，过于简单；价值在拖滑杆转动关节。

[来源](https://codepen.io/BarbWire/pen/LERaBbw)｜第八轮 C126–C135｜截图从左到右：默认画面

![C128](images/C128.jpg)

### C129 山湖分界／倒影扰动

是两张技术说明卡，画面多为文字和滑杆；倒影靠随机噪声滤镜实时扭动，结果无法在需求里说清。

[来源](https://codepen.io/Raed-Ennab/pen/PwPaNGb)｜第八轮 C126–C135｜截图从左到右：默认画面

![C129](images/C129.jpg)

### C138 立体弹起书／翻页换景

弹起书只有纯色矩形书页和立牌，过于简单；翻页后立牌穿出书页，来源本身有破绽，价值在翻页动画。

[来源](https://codepen.io/bkrabach/pen/kMMVLa)｜第九轮 C136–C145｜截图从左到右：默认画面、翻页后

![C138](images/C138.jpg)

### C139 跨图标题／边界换色

演示标题跨图片变色的三种写法，图片是外链照片；其余只有文字，没有图形难点。

[来源](https://codepen.io/chand2004/pen/GRgRoEZ)｜第九轮 C136–C145｜截图从左到右：默认画面

![C139](images/C139.jpg)

### C141 环形色片／折面交叠

一叠旋转的彩色方块，静止时很小也过于简单；颜色每次随机，价值在旋转动画。

[来源](https://codepen.io/hakimel/pen/kXwRmn)｜第九轮 C136–C145｜截图从左到右：默认画面

![C141](images/C141.jpg)

### C142 三色齿轮／轮齿交错

是一家公司的标志加三个齿轮，扁平且过于简单；价值在齿轮转动。

[来源](https://codepen.io/iwd/pen/yXWqKW)｜第九轮 C136–C145｜截图从左到右：默认画面

![C142](images/C142.jpg)

### C143 隧道错觉／套框消失点

一组同心方框，过于简单；价值在缩放动画。

[来源](https://codepen.io/jh3y/pen/XZGMqV)｜第九轮 C136–C145｜截图从左到右：动画中的画面

![C143](images/C143.jpg)

### C145 售货柜／玻璃反光

售货机里的商品全是外链图片，云端打不开；其余是按钮界面，价值在选购流程。

[来源](https://codepen.io/mayuk/pen/VwppeEb)｜第九轮 C136–C145｜截图从左到右：默认画面（图片未加载）

![C145](images/C145.jpg)

### C146 圆形条纹遮罩／交集合成

讲遮罩合成的说明页，主体是一张猫的外链照片加几个复选框和下拉框，图形简单。

[来源](https://codepen.io/web-dot-dev/pen/zxvjbyZ)｜第十轮 C146–C155｜截图从左到右：默认画面

![C146](images/C146.jpg)

### C148 包装盒展开网／底板侧片

两张纸箱贴图是外链，云端打不开；默认只有一个平面方框，价值在拖拽部件和折叠动画。

[来源](https://codepen.io/Skrypt/pen/DpBYBN)｜第十轮 C146–C155｜截图从左到右：默认画面

![C148](images/C148.jpg)

### C161 视点射线／像平面投影

讲投影原理的线条示意图，由外链的 p5.js 画出，平面线条简单，价值在旋转演示。

[来源](https://codepen.io/kynd/pen/pPqOYP)｜第十一轮 C156–C165｜截图从左到右：开场画面、几秒后

![C161](images/C161.jpg)

### C162 背景条纹／对比错觉

黑白竖条的视错觉，只有几个横条在移动，静止后就是普通条纹，太简单。

[来源](https://codepen.io/ludviglindblom/pen/nOePBM)｜第十一轮 C156–C165｜截图从左到右：开场画面、几秒后

![C162](images/C162.jpg)

### C164 厚书／书脊翻开

翻书效果靠滚动驱动，封面、书脊和内页全是外链图片，静止时只剩一本合着的书。

[来源](https://codepen.io/mdmen/pen/jEELzeN)｜第十一轮 C156–C165｜截图从左到右：开场画面、几秒后

![C164](images/C164.jpg)

### C165 圆形窗口／滚动换景

圆形窗口里外是两张外链照片，靠滚动放大切换，图形本身只有一个圆。

[来源](https://codepen.io/mysth/pen/MYaXprm)｜第十一轮 C156–C165｜截图从左到右：开场画面、几秒后

![C165](images/C165.jpg)

### C169 多折面邀请卡／滚动展开

五张外链占位图已经失效，只剩纯色卡片；价值在滚动时逐面展开，静止画面太简单。

[来源](https://codepen.io/cballenar/pen/mdKwxjx)｜第十二轮 C166–C175｜截图从左到右：开场画面、几秒后

![C169](images/C169.jpg)

### C170 行星轨道／俯视斜视／土星环

大面积黑底，行星只是很小的灰色圆点；价值在公转动画和数据切换，静止后内容少。

[来源](https://codepen.io/cope/pen/bNyyBp)｜第十二轮 C166–C175｜截图从左到右：开场画面、几秒后、切到 3D 视角

![C170](images/C170.jpg)

### C171 网格立方体／俯视切换

三维编辑器的操作界面，默认只有一张网格地面和工具按钮；价值在拖拽搭方块，图标是外链图。

[来源](https://codepen.io/eternalsunshineofspotlessmind/pen/bGRdPoz)｜第十二轮 C166–C175｜截图从左到右：开场画面、几秒后

![C171](images/C171.jpg)

### C172 条纹包裹翻片／露出内卡

一个红白条纹方盒不停旋转，静止后只有三个条纹面，太简单；点开后的卡片是外链图片。

[来源](https://codepen.io/ovdojoey/pen/pgozGX)｜第十二轮 C166–C175｜截图从左到右：开场画面、几秒后

![C172](images/C172.jpg)

### C175 多面人体／填充线框切换

人体图形在页面里被排到窗口上方以外，只看得到一列选项，来源本身就是坏的。

[来源](https://codepen.io/Awah/pen/pjXPxy)｜第十二轮 C166–C175｜截图从左到右：开场画面、几秒后

![C175](images/C175.jpg)

### C179 体素角色／砖墙走廊

一个带选人界面的小游戏，价值在走动和闯关；默认只有一个不停转动的方块小人，黑色上衣和背景混在一起。

[来源](https://codepen.io/medrupaloscil/pen/JjNRVba)｜第十三轮 C176–C185｜截图从左到右：开场画面、几秒后

![C179](images/C179.jpg)

### C180 九宫格重排／跨格边界

九宫格拼图游戏，画面就是一张外链名画切成九块，价值在拖拽换位。

[来源](https://codepen.io/ol-ivier/pen/emdZKNP)｜第十三轮 C176–C185｜截图从左到右：开场画面、几秒后

![C180](images/C180.jpg)

### C182 大理石锥体／错位拆层

石头贴图是外链图片，云端打不开，只剩黑底上几乎看不见的暗色锥体；价值在旋转拆层。

[来源](https://codepen.io/thebabydino/pen/adYaQX)｜第十三轮 C176–C185｜截图从左到右：开场画面、几秒后

![C182](images/C182.jpg)

### C185 玻璃框／模糊与彩边拆层

一个模糊方框压在一行字上，变化全靠外链的调参面板，静止画面太简单。

[来源](https://codepen.io/jh3y/pen/GgJYjXW)｜第十三轮 C176–C185｜截图从左到右：开场画面、几秒后

![C185](images/C185.jpg)

### C188 透明立方体／六面分离

一个半透明小方块，只有六个面，太简单；拆开六面要靠外链的调参面板，和已入库的 C176 也重复。

[来源](https://codepen.io/jh3y/pen/QWELPQg)｜第十四轮 C186–C195｜截图从左到右：开场画面、几秒后

![C188](images/C188.jpg)

### C192 坡屋沿路递进／彼此遮挡

屋顶和门的贴图是外链图片，云端打不开，只剩没有屋顶的灰白墙板；价值在随机开关门。

[来源](https://codepen.io/joegaffey/pen/YLKVXg)｜第十四轮 C186–C195｜截图从左到右：开场画面、几秒后

![C192](images/C192.jpg)

### C193 林间木桥／河岸与树冠

3000×3000 的大地图，一屏只能看到一角，要靠滚动浏览；摇树掉苹果依赖 jQuery 动画。

[来源](https://codepen.io/jonathan-huffman/pen/wLGdPX)｜第十四轮 C186–C195｜截图从左到右：开场画面、几秒后

![C193](images/C193.jpg)

### C196 中央幕口／键盘揭幕

要按回车才开始，价值在拉幕动画；幕布是外链图片，拉开后只剩黑底上的 “Hello There!”。

[来源](https://codepen.io/wadeben/pen/RwNJXzb)｜第十五轮 C196–C205｜截图从左到右：默认画面、按回车、动画结束后

![C196](images/C196.jpg)

### C200 像素娃娃机／抓爪横移

像素抓娃娃小游戏，价值在按住按钮移动抓爪；默认画面是平面像素贴图，没有空间难度。

[来源](https://codepen.io/ghostwrk/pen/VYwWdBJ)｜第十五轮 C196–C205｜截图从左到右：开场画面、几秒后

![C200](images/C200.jpg)

### C202 瓶身／双层透明波浪

瓶子和波浪是两张外链图片，云端打不开，只剩 “Loading...” 一行字。

[来源](https://codepen.io/phatros/pen/voYWvQ)｜第十五轮 C196–C205｜截图从左到右：开场画面、几秒后

![C202](images/C202.jpg)

### C203 平面方形／等轴方体成形

先是一个方块平面，再逐步长成方体，价值在讲解动画；最后只是一个普通方块，太简单。

[来源](https://codepen.io/scootman/pen/QWvYoyY)｜第十五轮 C196–C205｜截图从左到右：开场画面、几秒后

![C203](images/C203.jpg)

### C204 多色曲线／轮廓嵌套

画面全由五个外链脚本实时生成，云端只剩一个输入框和按钮，每次结果也不同。

[来源](https://codepen.io/tfrere/pen/bNwxYOV)｜第十五轮 C196–C205｜截图从左到右：默认画面

![C204](images/C204.jpg)

### C205 发光条带／盘绕透叠

发光曲线由外链的 p5.js 实时画在画布上，不停生长且每次不同，静止后没有可描述的固定形状。

[来源](https://codepen.io/tsuhre/pen/YzgEWPa)｜第十五轮 C196–C205｜截图从左到右：其中一刻

![C205](images/C205.jpg)

### C206 跟随透镜／局部色散

玻璃镜片跟着指针移动，折射靠脚本实时计算；静止后只是一行标题上压着一个模糊圆片。

[来源](https://codepen.io/Enrichr-Dev/pen/YPZdjOa)｜第十六轮 C206–C215｜截图从左到右：开场画面、几秒后

![C206](images/C206.jpg)

### C207 木柜抽屉／照片拼贴

柜子和照片都是外链图片，已经失效，只剩一个圆框和几条黑线；还带开抽屉的声音。

[来源](https://codepen.io/FlyBirds-Box/pen/VxLBjg)｜第十六轮 C206–C215｜截图从左到右：开场画面、几秒后

![C207](images/C207.jpg)

### C209 双图拼接／斜切遮罩

三张外链照片斜切拼接，照片已经失效，代码只负责切角。

[来源](https://codepen.io/astrotim/pen/eYKMmR)｜第十六轮 C206–C215｜截图从左到右：开场画面、几秒后

![C209](images/C209.jpg)

### C211 纹理隧道／四面消失点

隧道四面都是外链贴图，云端打不开，只剩接近全黑的画面；价值在向前移动的动画。

[来源](https://codepen.io/lewerton/pen/qrRLgO)｜第十六轮 C206–C215｜截图从左到右：开场画面、几秒后

![C211](images/C211.jpg)

### C213 XYZ 纸雕／内凹渐层

纸雕的九层全是外链 PNG，云端打不开，只剩黑屏。

[来源](https://codepen.io/tobiasdev/pen/VyvEaK)｜第十六轮 C206–C215｜截图从左到右：开场画面、几秒后

![C213](images/C213.jpg)

### C218 三叶结／上跨下穿／描线填色

一枚单色的三叶结图标，只有一条路径，太简单；价值在描线动画。

[来源](https://codepen.io/thomasabishop/pen/vQBLYZ)｜第十七轮 C216–C225｜截图从左到右：开场画面、几秒后

![C218](images/C218.jpg)

### C222 分层霸王龙头／截面深腔／指针转向

做成 GT 后由用户删除：画面阴森，看不出是什么动物。用户 2026-12-27 原话：“有一个比较阴森的案例，展示的是黑暗中的一个不知道什么动物的头部，把它删去，用最后一个案例替代它”。原 case-355-T1 的编号改给 C255。

[来源](https://codepen.io/noahblon/pen/mRvOzq)｜第十七轮 C216–C225｜截图从左到右：删除前的 GT

![C222](images/C222.jpg)

### C223 三层照片架／板面厚度／镜头放大

九张照片全是外链图片，云端打不开，只剩空架子；价值在镜头推近的动画。

[来源](https://codepen.io/peterwestendorp/pen/nLGVXP)｜第十七轮 C216–C225｜截图从左到右：开场画面、几秒后

![C223](images/C223.jpg)

### C224 多层采光方片／层距调节／边厚变化

把同一张外链图片叠三十五层做厚度，颜色全来自图片，图形只有一个圆角方块。

[来源](https://codepen.io/sunkanmii-the-styleful/pen/vELMoMZ)｜第十七轮 C216–C225｜截图从左到右：开场画面、几秒后

![C224](images/C224.jpg)

### C225 相片立方体／滚动转面／相邻共棱

六张外链照片贴成方盒，云端打不开；转面靠滚动驱动。

[来源](https://codepen.io/t_afif/pen/BaOyROR)｜第十七轮 C216–C225｜截图从左到右：开场画面、几秒后

![C225](images/C225.jpg)

### C229 滚动百叶窗／叶片卷起／玻璃后角色

百叶窗靠滚动收放，准静态留不住；收起后窗里的卡通人物和标题字体都是外部文件。

[来源](https://codepen.io/jh3y/pen/RwBRyzb)｜第十八轮 C226–C235｜截图从左到右：开场画面、滚到底

![C229](images/C229.jpg)

### C230 机械机器人／腹舱齿轮／前后手臂

与已入库的 C163（case-322-T1）是同一台机器人，代码除标题外完全一样，属于重复收集。

[来源](https://codepen.io/omar-rizaq/pen/RNbVXZK)｜第十八轮 C226–C235｜截图从左到右：C230 来源、已入库的 case-322-T1

![C230](images/C230.jpg)

### C233 越框骑手／照片解构／剪影分层

价值在两张外链运动照片和滚动时的弹出效果，开场只有一行标题。

[来源](https://codepen.io/dpletiko/pen/oNJrKze)｜第十八轮 C226–C235｜截图从左到右：开场画面、几秒后

![C233](images/C233.jpg)

### C234 城市桥拱／远山近桥／多速视差

全是平涂的矩形和三角形，没有阴影和立体；价值在多层视差滚动。

[来源](https://codepen.io/ibrahim-munsif-mohamed/pen/dyqWRpG)｜第十八轮 C226–C235｜截图从左到右：开场画面、几秒后

![C234](images/C234.jpg)

### C236 滚动分区／鼓面斜边／多段遮罩

三块渐变色条靠滚动变换裁剪形状，停住后只有几个平面图形。

[来源](https://codepen.io/Enrichr-Dev/pen/pveqZZo)｜第十九轮 C236–C245｜截图从左到右：开场画面、几秒后

![C236](images/C236.jpg)

### C237 透明点阵立方体／层间扭转

立方体只由 2px 白点排成，截图里几乎看不清；价值在一层层扭转的动画。

[来源](https://codepen.io/davidkpiano/pen/XbpEKe)｜第十九轮 C236–C245｜截图从左到右：开场画面、几秒后

![C237](images/C237.jpg)

### C238 下折前门／板边厚度／背光窗口

只有一个按钮和一块灰板，点开后是一块白光和一块翻下来的板，太简单。

[来源](https://codepen.io/marcelodavanzo/pen/zvJqRK)｜第十九轮 C236–C245｜截图从左到右：关上、点开后

![C238](images/C238.jpg)

### C240 植物切面／中心空腔／双圈圆点

脚本随机排出的几千个细圆圈，纯平面图案，没法逐项写需求和评测。

[来源](https://codepen.io/scorch/pen/gWdKwo)｜第十九轮 C236–C245｜截图从左到右：开场画面、几秒后

![C240](images/C240.jpg)

### C245 立体字母A／可拆侧壁／内孔板厚

草地、泥土和字母表面全是外链图片，云端打不开；主体又一直在转。

[来源](https://codepen.io/dulnan/pen/QvbGYN)｜第十九轮 C236–C245｜截图从左到右：开场画面、几秒后

![C245](images/C245.jpg)

### C249 书籍爆炸图／封面书脊分离／页块固定

默认角度只看得到几条细线和一块白板，要靠调参面板转动才看得出是书。

[来源](https://codepen.io/jh3y/pen/ZEOzNbm)｜第二十轮 C246–C255｜截图从左到右：开场画面、几秒后

![C249](images/C249.jpg)

### C254 弧形杯碗／双层波纹／杯壁裁切

只有一个小高脚杯，由半圆、竖条和椭圆组成，太简单；价值在液面波动。

[来源](https://codepen.io/maja127/pen/poJzzEe)｜第二十轮 C246–C255｜截图从左到右：开场画面、指针放上后

![C254](images/C254.jpg)

### C256 红色折带／悬停展开／绕卡片边

只有一张灰卡片，指针放上后伸出一条折边丝带，太简单。

[来源](https://codepen.io/greynor/pen/WNLPJE)｜第二十一轮 C256–C265｜截图从左到右：开场画面、指针放上后

![C256](images/C256.jpg)

### C257 曲面书封／厚页块／弯曲遮挡

书封和书页都是外链图片，云端打不开，只剩白盒子和几条线；价值在翻页动画。

[来源](https://codepen.io/picacure/pen/NWMJbb)｜第二十一轮 C256–C265｜截图从左到右：开场画面、几秒后

![C257](images/C257.jpg)

### C260 纸飞机／圆盘遮挡／绕行再现

一个平涂蓝色圆和一架四个三角形拼的纸飞机，太简单；价值在绕行动画。

[来源](https://codepen.io/manonsmnn/pen/JjLbmge)｜第二十一轮 C256–C265｜截图从左到右：开场画面、几秒后

![C260](images/C260.jpg)

### C262 可拖转灯笼／SVG线稿／尺寸标注

图纸全靠作者的外部脚本画出，这些脚本没有随源码保存，主画面是空的。

[来源](https://isaacrowntree.com/linework/)｜第二十一轮 C256–C265｜截图从左到右：开场画面、几秒后

![C262](images/C262.jpg)

### C268 

墙上十八幅画全是外部随机图片，云端打不开，只剩破图标；画面其余部分只有灰墙和灯。

[来源](https://codepen.io/raivaibhav/pen/WNjaqOw)｜第二十二轮 C266–C275｜截图从左到右：开场画面、几秒后

![C268](images/C268.jpg)

### C272 

和已入库的 case-327 是同一台笔记本，来源代码 736 行里 711 行相同，只是换成了自动旋转。

[来源](https://codepen.io/viktorkovalenko/pen/QaGmNq)｜第二十二轮 C266–C275｜截图从左到右：开场画面、几秒后

![C272](images/C272.jpg)

### C282 

书的封面、书脊和护封全是外部图片，云端打不开，只剩一个纯色盒子；价值在拖动旋转。

[来源](https://codepen.io/DeyJordan/pen/xbVPmmv)｜第二十三轮 C276–C285｜截图从左到右：开场画面、勾选护封后

![C282](images/C282.jpg)

### C289 

是一个折纸编辑器工具，不是一幅画面；依赖整站脚本和 three.js，画面主体只有一张方形纸。

[来源](https://origamio.hannesgao.workers.dev/)｜第二十四轮 C286–C300｜截图从左到右：开场画面、几秒后

![C289](images/C289.jpg)

### C292 等轴房屋编辑器

是一个等轴房屋编辑器工具，打开先弹出模板选择窗口；内容多、交互多，没法收成一个静态页面。

[来源](https://guim31.github.io/isometric-house-builder/)｜第二十四轮 C286–C300｜截图从左到右：开场画面、几秒后

![C292](images/C292.jpg)

### C293 市场规模流程图

平面流程图，没有立体内容；靠脚本逐步画出，云端停在半透明的开头。

[来源](https://codepen.io/kentchangdesign/pen/VrgoWY)｜第二十四轮 C286–C300｜截图从左到右：开场画面、几秒后

![C293](images/C293.jpg)

### C294 立体抽屉／弹出表情

画面大半是系统表情和发光气泡，抽屉只有几个面，下方表情被窗口截断；价值在开合和漂浮动画。

[来源](https://codepen.io/editor/aledebarba/pen/019055ff-5172-7bcd-89ef-16c7e39ef484?panel=details)｜第二十四轮 C286–C300｜截图从左到右：开场画面

![C294](images/C294.jpg)

### C295 深红小盒／压纹

戒指盒很小，盒子和戒指都是平面图形，打开后也没有立体结构，太简单。

[来源](https://codepen.io/lenasta92579651/pen/KKXbqWz)｜第二十四轮 C286–C300｜截图从左到右：合上、点开后

![C295](images/C295.jpg)

### C297 等轴机箱拆解（组件库）

是一个 React 组件库的源码，没有可以直接打开的页面。

[来源](https://isometric.buildlab.in/components/pc-case/)｜第二十四轮 C286–C300｜截图从左到右：没有可打开的页面

![C297](images/C297.jpg)

### C298 村庄全景／多层远山

村庄画在 Canvas 上，靠外部脚本实时绘制，页面里还有一整块天气和时间的滑杆面板；换成网页结构等于重做。

[来源](https://hilman2.github.io/village-world/)｜第二十四轮 C286–C300｜截图从左到右：开场画面

![C298](images/C298.jpg)

### C299 人眼剖面图工具页

是一个教学网站的工具页，带导航、长文和一堆控件，立体内容只占一小块。

[来源](https://studywithstem.github.io/tools/biology/human-eye/index.html)｜第二十四轮 C286–C300｜截图从左到右：开场画面、几秒后

![C299](images/C299.jpg)

### C300 伊斯兰几何纹样工具页

是一个纹样生成工具页，纹样是平面的，右侧整列都是滑杆和按钮。

[来源](https://evoluteur.github.io/islamic-patterns/)｜第二十四轮 C286–C300｜截图从左到右：开场画面、几秒后

![C300](images/C300.jpg)

## 第二批 C301–C720

### C302 黄色方柱等轴城市

楼房都是同一种纯黄方柱，路面是灰条，细节少；等轴城市已有多个更丰富的案例，题材重复。

[来源](https://codepen.io/karimmaassen/pen/nOPJpk)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C302](images/C302.jpg)

### C303 等轴网格上的堆叠精灵

画面主体只有一张空网格和一个绿色小圆，立体效果靠上千层叠片加拖动旋转才看得出来。

[来源](https://codepen.io/FlokiTV/pen/WNRedMd)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C303](images/C303.jpg)

### C304 等轴绿色方块

只有一个三面的扁方块，太简单。

[来源](https://codepen.io/Callomax/pen/jWproo)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C304](images/C304.jpg)

### C305 动画等轴城市地图

城市里的建筑和车全部是外部图片，已经打不开，只剩一块绿地。

[来源](https://codepen.io/danbovey/pen/JoarQm)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C305](images/C305.jpg)

### C306 等轴小木屋

一块草地加一间几个面的小屋，太简单，屋子还停在半透明状态。

[来源](https://codepen.io/dpyudha/pen/MrNrNq)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C306](images/C306.jpg)

### C307 线框里的发光方块

一个线框盒套一个白方块，太简单，价值在发光动画。

[来源](https://codepen.io/jdniki/pen/MbBgOY)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C307](images/C307.jpg)

### C308 等轴瓦片地图

地图瓦片依赖外部图片，打不开，画面是空的。

[来源](https://codepen.io/hzrd149/pen/bdvrjM)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C308](images/C308.jpg)

### C311 数据面板首页

普通后台面板，卡片加列表，属于常见布局。

[来源](https://codepen.io/afontcu/pen/dJpYdN)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C311](images/C311.jpg)

### C312 企业门户面板

普通后台面板，侧栏加卡片，头图和头像是外部照片。

[来源](https://codepen.io/trooperandz/pen/EOgJvg)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C312](images/C312.jpg)

### C313 楼宇设备数据面板

控件依赖外部组件库，加载不出来，只剩几行文字。

[来源](https://codepen.io/andreihodorog94/pen/yGPmGE)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C313](images/C313.jpg)

### C314 第一视角画廊

主体的三幅画是外部图片，云端打不开，画框里是黑的；转身靠指针位置连续变化，去掉后默认画面只剩一间空房间。

[来源](https://codepen.io/ivorjetski/pen/gOPOvdB)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C314](images/C314.jpg)

### C315 科幻吸尘飞船油画

画面是几百块不规则的手绘形状和渐变，文字没法说清楚每一块的位置和形状，写不出能对照的要求。

[来源](https://codepen.io/ivorjetski/pen/ZEyyzXm)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C315](images/C315.jpg)

### C316 宝丽来相机

画得细，但机身中间是 Polaroid 商标和彩虹条，真实品牌是画面主体；拍立得已有 case-234。

[来源](https://codepen.io/kassandrasanch/pen/WNxJZyz)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C316](images/C316.jpg)

### C317 日落草原

一整幅纯 CSS 的夕阳草原，层次丰富，画面很好。第一遍云端画不出来就先淘汰了，后来等得更久才画出来（约半分钟一张）。50 个已经收满，没有补进去；如果想要，可以补收或替换，但渲染很慢，评测截图也会慢。

[来源](https://codepen.io/ivorjetski/pen/yLjeqgb)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900，加长等待后重拍

![C317](images/C317.jpg)

### C318 移动方块练习

页面只有两个按钮，图形不显示。

[来源](https://codepen.io/AMSteffensen/pen/ZmoWgK)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C318](images/C318.jpg)

### C319 相机应用图标

一个圆角方块加几层圆环，太简单。

[来源](https://codepen.io/oh/pen/DPpGKN)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C319](images/C319.jpg)

### C320 绿色字终端屏

只有几行绿色文字，太简单。

[来源](https://codepen.io/Larry4ce/pen/gzrBPg)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C320](images/C320.jpg)

### C321 老式显示器文字效果

只有一段发绿光的文字，太简单。

[来源](https://codepen.io/farisk/pen/OYyLzO)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C321](images/C321.jpg)

### C325 塔楼长发剪影

单个元素里嵌的整幅矢量剪影，全是不规则轮廓，取材自知名动画，文字没法说清形状。

[来源](https://codepen.io/robleto/pen/RwEvZRN)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C325](images/C325.jpg)

### C326 月夜海面帆船

平面剪影，层次只有天空、山和水，太简单；同类海面题材已有多个。

[来源](https://codepen.io/robleto/pen/XWovpNO)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C326](images/C326.jpg)

### C327 掌心写字的手

手掌是一整块不规则手绘轮廓，画面取自知名电视剧。

[来源](https://codepen.io/robleto/pen/JjwaYVX)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C327](images/C327.jpg)

### C328 公牛剪影

只有一块不规则剪影，太简单。

[来源](https://codepen.io/robleto/pen/OJrqaOd)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C328](images/C328.jpg)

### C329 灰白彭罗斯三角

只有三块多边形，同类不可能三角已有 5 个以上案例。

[来源](https://codepen.io/robleto/pen/BavPGGx)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C329](images/C329.jpg)

### C331 红底拉面图标

红方块里一只小碗，图形少，太简单；拉面已收 case-409。

[来源](https://codepen.io/safikumar00/pen/YzMVeOG)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C331](images/C331.jpg)

### C332 披萨和冰淇淋

几个圆和三角，太简单。

[来源](https://codepen.io/shlokd/pen/EGebaE)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C332](images/C332.jpg)

### C333 极简白色挂钟

表盘只有两个数字和三根针，太简单；指针跟随当前时间。

[来源](https://codepen.io/nathantaylor/pen/xgROyP)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C333](images/C333.jpg)

### C334 皮带手表

表带占满整列、表盘缩在左上角，主体小；表带纹理是重复的小格，指针还跟着真实时间走。

[来源](https://codepen.io/TheSisb/pen/DqBqXR)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C334](images/C334.jpg)

### C335 黑底黄圈表盘

一个圆圈和三根针，太简单；指针跟随当前时间。

[来源](https://codepen.io/artcoholic/pen/oBqwww)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C335](images/C335.jpg)

### C336 白色表盘

平面表盘加刻度，常见做法；指针跟随当前时间。

[来源](https://codepen.io/davechiu/pen/jEmmxG)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C336](images/C336.jpg)

### C337 蓝底红框时钟

平面表盘，四个数字三根针，太简单。

[来源](https://codepen.io/rapidrob/pen/nXoeLV)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C337](images/C337.jpg)

### C338 圣诞卡车

车身大面积是可口可乐商标，真实品牌是主体；三维货车已收 case-411。

[来源](https://codepen.io/jh3y/pen/MWjyoLY)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C338](images/C338.jpg)

### C339 蓝色小货车

平面小图，几个矩形和圆，太简单。

[来源](https://codepen.io/bauerc51/pen/BaZoGK)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C339](images/C339.jpg)

### C343 三维汽车

页面是空的，图形不显示。

[来源](https://codepen.io/youthfultubergirl/pen/XWWxXXy)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C343](images/C343.jpg)

### C344 环形数据源信息图

几个圆环排成弧形，平面、太简单。

[来源](https://codepen.io/tiago_parra/pen/WNJMdXx)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C344](images/C344.jpg)

### C345 网站统计信息图

平面圆环加数字，常见布局，内容是网站自己的统计。

[来源](https://codepen.io/tmrDevelops/pen/dPGjEY)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C345](images/C345.jpg)

### C346 食物卡片信息图

卡片里的图片都打不开，只剩白色方块。

[来源](https://codepen.io/serjuiced/pen/LGqmNv)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C346](images/C346.jpg)

### C347 堆叠比例条

三段圆角色块，太简单。

[来源](https://codepen.io/palampinen/pen/zoyEye)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C347](images/C347.jpg)

### C348 意大利航空登机牌

真实航空公司标志和票面是主体；普通卡片布局。

[来源](https://codepen.io/jorgemuza/pen/VwwwvYj)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C348](images/C348.jpg)

### C349 两张登机牌

普通卡片布局，二维码图片打不开，带真实航空公司名。

[来源](https://codepen.io/Nafi/pen/PGdKOL)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C349](images/C349.jpg)

### C350 汉莎登机牌

真实航空公司标志是主体；平面票面，常见做法。

[来源](https://codepen.io/_svpe/pen/rNNXvjR)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C350](images/C350.jpg)

### C351 紫色登机牌

普通表格式票面，二维码图片打不开。

[来源](https://codepen.io/JudeIV/pen/oNwvvbe)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C351](images/C351.jpg)

### C352 汉莎登机牌深色款

真实航空公司标志是主体，和 C350 几乎一样。

[来源](https://codepen.io/Hirame/pen/yJNNbM)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C352](images/C352.jpg)

### C353 手绘航线票

一张只有两块地图剪影和几行字的票，太简单。

[来源](https://codepen.io/ben24c/pen/MyVqvx)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C353](images/C353.jpg)

### C354 意大利航空登机牌绿色款

真实航空公司标志是主体，和 C348 几乎一样。

[来源](https://codepen.io/supah/pen/eZdxXM)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C354](images/C354.jpg)

### C355 收银小票

只有文字的长条小票，太简单，标志图片打不开。

[来源](https://codepen.io/jozu-escobar/pen/KKwmJxB)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C355](images/C355.jpg)

### C356 软浮雕播放按钮

四个按钮加进度条，太简单。

[来源](https://codepen.io/jackdomleo7/pen/GRpaNGp)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C356](images/C356.jpg)

### C357 软浮雕播放器浅色款

常见的软浮雕播放器，画面只有一个圆盘和按钮，网上同类教程很多。

[来源](https://codepen.io/mixj93/pen/yLybWGQ)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C357](images/C357.jpg)

### C358 软浮雕播放器深色款

整个画面接近全黑，几乎看不清层次；同类做法常见。

[来源](https://codepen.io/dilums/pen/JjoyaBO)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C358](images/C358.jpg)

### C359 软浮雕播放框

一个空白凹框加三个按钮，太简单。

[来源](https://codepen.io/omnisyx/pen/PodrqWo)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C359](images/C359.jpg)

### C360 两屏深色播放器

封面和图标大多是外部图片，已经打不开，按钮里是空的；同类软浮雕播放器常见。

[来源](https://codepen.io/smoothdev35/pen/WNvqjpL)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C360](images/C360.jpg)

### C361 花藤背景播放器

花藤和专辑封面是外部图片，占了主要画面。

[来源](https://codepen.io/RodenKerthin/pen/JjNKQVB)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C361](images/C361.jpg)

### C362 叠纸小卡片

一张小卡片下叠两层纸边，太简单。

[来源](https://codepen.io/kevinmanx/pen/kWvKLe)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C362](images/C362.jpg)

### C363 剪纸水潭

三团不规则的多层色块，形状没法用文字说清；同类剪纸水池已有 case-306。

[来源](https://codepen.io/JulienBarreira/pen/KmeGRV)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C363](images/C363.jpg)

### C364 六种纸张样式

六张小纸片陈列，每张只有一两处效果，太简单，其中一张是外部照片。

[来源](https://codepen.io/SamanRohanizade/pen/opgdKZ)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C364](images/C364.jpg)

### C365 带影子的两张纸

两个白色文字框，太简单。

[来源](https://codepen.io/v-sorokin/pen/kVLLLL)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C365](images/C365.jpg)

### C368 夜景螺旋灯塔

画面精细，但夜色、光束、远山、水面的构图和 case-254 基本相同，题材重复；灯塔已有 3 个案例。

[来源](https://codepen.io/clarkeJ/pen/poLKjKw)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C368](images/C368.jpg)

### C369 晴天红白灯塔

平面灯塔加几朵云，图形少，太简单；灯塔已有 3 个案例。

[来源](https://codepen.io/tuckermassad/pen/bPEEmL)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C369](images/C369.jpg)

### C370 灯塔徽标

小尺寸平面徽标，太简单。

[来源](https://codepen.io/ChristoSmuts/pen/bMLxOb)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C370](images/C370.jpg)

### C371 红底灯塔

几块平面色块，太简单。

[来源](https://codepen.io/DonSinDRom/pen/wvVoKm)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C371](images/C371.jpg)

### C372 条纹灯塔

几个矩形叠成，太简单。

[来源](https://codepen.io/BradleyPJ/pen/pbGPeV)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C372](images/C372.jpg)

### C373 灯塔诗歌页

圆形画面里的雨和灯塔是画布和外链图片，还带声音，靠脚本切换；去掉这些后只剩文字和一个圆。第一遍云端没画出来，后来才看到画面。

[来源](https://codepen.io/jcoulterdesign/pen/MVyOoZ)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900，加长等待后重拍

![C373](images/C373.jpg)

### C375 蒙德里安格子

黑线加色块的网格，常见练习，网上答案很多。

[来源](https://codepen.io/Wcc723/pen/zwaZmr)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C375](images/C375.jpg)

### C376 包豪斯明信片

平面文字加几条色带，太简单。

[来源](https://codepen.io/andypbrowne/pen/KoZJaw)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C376](images/C376.jpg)

### C377 网格海报

平面方格加圆角色块，常见网格海报做法。

[来源](https://codepen.io/GeorgePark/pen/gjMLXp)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C377](images/C377.jpg)

### C378 瑞士风格音乐海报

平面文字加七个小方块，太简单；同类已收 case-418。

[来源](https://codepen.io/IevaOzolite/pen/MGwmgW)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C378](images/C378.jpg)

### C379 包豪斯展览海报

几行字加一个红方块，太简单。

[来源](https://codepen.io/jensimmons/pen/pOwZrw)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C379](images/C379.jpg)

### C380 几何拼色音乐海报

平面几何色块拼图，常见网格海报做法；用了真实乐队名。

[来源](https://codepen.io/GeorgePark/pen/ajwbGL)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C380](images/C380.jpg)

### C381 小磁带

尺寸小、细节少，磁带已有多个更细的案例。

[来源](https://codepen.io/aladinbs/pen/ZGdrEj)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C381](images/C381.jpg)

### C382 米色收音机

图形少，太简单；收音机已有 case-231。

[来源](https://codepen.io/kris_kodira/pen/zRmgvM)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C382](images/C382.jpg)

### C383 棕色收音机

平面矩形加两只圆喇叭，太简单。

[来源](https://codepen.io/kushalpandya/pen/AaPXzD)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C383](images/C383.jpg)

### C385 黑色磁带

平面磁带，已收更细的 case-414，题材重复。

[来源](https://codepen.io/banik/pen/qMVYXL)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C385](images/C385.jpg)

### C387 木壳桌面收音机

木纹、网布和金属面板都靠外部图片，其中一张已经打不开；正面有真实品牌名 SANGEAN。

[来源](https://codepen.io/swordys/pen/rMygjR)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C387](images/C387.jpg)

### C388 蓝底手写体立体字

两行花体字加阴影，太简单，字形依赖网页字体。

[来源](https://codepen.io/noahblon/pen/ExwmWq)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C388](images/C388.jpg)

### C389 复古立体字

一个词加多层阴影，太简单；立体字已收 case-416。

[来源](https://codepen.io/ThibaultJanBeyer/pen/xOgmvz)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C389](images/C389.jpg)

### C391 环绕圆筒的字

只有一圈字母，价值在旋转动画。

[来源](https://codepen.io/meodai/pen/ZYOyqBo)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C391](images/C391.jpg)

### C392 三种文字效果

三条互不相关的文字样式陈列，中间的折叠字常见，网上答案很多。

[来源](https://codepen.io/beau/pen/nmJgzb)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C392](images/C392.jpg)

### C393 透视花体字

一个词，太简单。

[来源](https://codepen.io/TimLamber/pen/bGEPWy)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C393](images/C393.jpg)

### C394 紫色彭罗斯三角

三块多边形，太简单；同类已有多个。

[来源](https://codepen.io/rachel_web/pen/jbqLbB)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C394](images/C394.jpg)

### C395 砖块彭罗斯三角

橙色方块拼成的不可能三角，和 case-349 基本相同。

[来源](https://codepen.io/MisterCurtis/pen/gaoJKg)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C395](images/C395.jpg)

### C396 白砖不可能图形

几块白砖，太简单；同类已有多个。

[来源](https://codepen.io/thebabydino/pen/porPzx)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C396](images/C396.jpg)

### C398 照片编织纹理

画面由随机外部照片切片组成，每次都不同。

[来源](https://codepen.io/josetxu/pen/RweVeBZ)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C398](images/C398.jpg)

### C399 相机镜头带滑杆

镜头叶片是外部图片，尺寸小；镜头已有 case-298、case-363。

[来源](https://codepen.io/tharesh/pen/nppzVE)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C399](images/C399.jpg)

### C400 黑色旁轴相机

平面正面图，细节少，太简单。

[来源](https://codepen.io/mostafazke/pen/WXmJGp)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C400](images/C400.jpg)

### C401 相机镜头

和 C399 几乎相同。

[来源](https://codepen.io/samy-r/pen/wBBeON)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C401](images/C401.jpg)

### C402 青绿色相机

几个圆和矩形，太简单；相机已有多个。

[来源](https://codepen.io/JelleDS/pen/rbJOZw)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C402](images/C402.jpg)

### C404 小相机图标

只有一个很小的图标，太简单。

[来源](https://codepen.io/malei0311/pen/gBpuq)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C404](images/C404.jpg)

### C407 九宫格鼓机

九个纯色格子加字母，太简单。

[来源](https://codepen.io/bauhouse/pen/gKKYPp)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C407](images/C407.jpg)

### C408 彩色玻璃窗

后面的风景是一张外部照片，占了主要画面；彩色玻璃靠它才成立。

[来源](https://codepen.io/anthesema/pen/LaYBPa)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C408](images/C408.jpg)

### C409 黑色马赛克纹样

单一重复底纹，几乎全黑，太简单。

[来源](https://codepen.io/spartanatreyu/pen/Yzbmvbr)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C409](images/C409.jpg)

### C410 流动彩色玻璃

一整片模糊色块，没有可以描述的结构。

[来源](https://codepen.io/hylobates-lar/pen/GRowVvx)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C410](images/C410.jpg)

### C411 赖特风格彩色玻璃窗

只有横竖直线分格和人字纹，底色近乎一样，平面、难点少。

[来源](https://codepen.io/wendee/pen/ybpPar)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C411](images/C411.jpg)

### C412 彩色玻璃生成器

画在画布上，页面是空的。

[来源](https://codepen.io/FlyC/pen/LRjPba)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C412](images/C412.jpg)

### C413 马赛克文字

页面只显示几列小点，图形不完整。

[来源](https://codepen.io/nelsonswork/pen/QyPYYB)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C413](images/C413.jpg)

### C414 三维国际象棋盘

棋盘很小，棋子是系统自带的象棋字符，太简单。

[来源](https://codepen.io/salt/pen/poKeexL)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C414](images/C414.jpg)

### C415 包豪斯国际象棋

是一个完整的可下棋程序，默认停在开场图标；依赖脚本，没法收成静态页面。

[来源](https://codepen.io/juliangarnier/pen/kxGRvV)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C415](images/C415.jpg)

### C416 三维国际象棋残局

近三千个元素、七十多万字的样式，云端很慢，棋子是逐层堆出来的；要求写不清楚，页面也过大。

[来源](https://codepen.io/grantjenkins/pen/QWmNYdM)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C416](images/C416.jpg)

### C417 汽车转速和车速表

两只表盘是大量重复的刻度和数字，平面；靠右上角两个调试输入框改数值，3 秒后自己归零。

[来源](https://codepen.io/wanroulin/pen/YLjOLW)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C417](images/C417.jpg)

### C418 带换挡的汽车仪表

和 C417 同一套表盘，多了一整列调试滑杆和大字提示。

[来源](https://codepen.io/cfmano/pen/MJGYzo)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C418](images/C418.jpg)

### C419 科幻汽车仪表

默认只有一个启动按钮，内容要点击后播放动画才出现。

[来源](https://codepen.io/Manoj-EU/pen/MYeoZvb)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C419](images/C419.jpg)

### C420 火箭座舱

页面只显示一大段源码文字，没有画面。

[来源](https://codepen.io/mo-ro/pen/oNjEQoo)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C420](images/C420.jpg)

### C421 红色礼盒开发步骤

和已收的 case-440 同一作者、同一礼盒，这是没有蝴蝶结的中间版本，还带调试滑杆。

[来源](https://codepen.io/johnnyfekete/pen/XWjMEJR)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C421](images/C421.jpg)

### C423 信封动画

默认只有一块白板和一行字，内容在动画里。

[来源](https://codepen.io/robsonsilva/pen/OWeNRL)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C423](images/C423.jpg)

### C424 圣诞礼盒彩蛋

一个黑色方盒加标题，雪花是画布随机画的。

[来源](https://codepen.io/jankohlbach/pen/yLzVbpw)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C424](images/C424.jpg)

### C425 纸箱复选框

只有一个很小的纸箱图标，太简单。

[来源](https://codepen.io/simeydotme/pen/ZjyvXa)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C425](images/C425.jpg)

### C426 杂志跨页

一张大照片加三栏文字，常见杂志排版，照片是主体。

[来源](https://codepen.io/brianhaferkamp/pen/NEyGrv)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C426](images/C426.jpg)

### C427 游戏杂志页

常见的杂志网格排版。

[来源](https://codepen.io/panvicka/pen/wvJVgBR)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C427](images/C427.jpg)

### C428 游戏杂志页霓虹款

常见的杂志网格排版，照片是外部图片。

[来源](https://codepen.io/kmongy/pen/mdmyPgr)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C428](images/C428.jpg)

### C429 三维盆栽

花盆和植物贴的都是外部照片，页面还带调试面板。

[来源](https://codepen.io/jh3y/pen/oNLNZMR)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C429](images/C429.jpg)

### C430 单株盆栽

几片平面叶子加一个花盆，太简单。

[来源](https://codepen.io/tiger2380/pen/EazRmp)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C430](images/C430.jpg)

### C431 书堆盆栽与花架

平面图形，两组植物分散在两侧，层次少；叶片靠随机轻摆的动画。

[来源](https://codepen.io/elorenn/pen/GMRygG)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C431](images/C431.jpg)

### C432 仙人掌小盆栽

很小的平面图标，太简单。

[来源](https://codepen.io/kaypea/pen/MJqgxv)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C432](images/C432.jpg)

### C433 仙人掌涂色页

整幅手绘线稿，上百条不规则曲线，文字没法说清楚。

[来源](https://codepen.io/Lubna/pen/RwPYjGB)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C433](images/C433.jpg)

### C434 行星火箭时间线

默认只有一枚平面火箭，其余内容靠向下滚动逐段出现，页面很长。

[来源](https://codepen.io/extrachrisb/pen/Rdvxoy)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C434](images/C434.jpg)

### C435 太空任务

页面几乎是空的，图形不显示。

[来源](https://codepen.io/ahmed-attia/pen/oNWvdNd)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C435](images/C435.jpg)

### C436 宇航员小图

平面小图，太简单；人物轮廓不规则。

[来源](https://codepen.io/Coding-Artist/pen/gjZJOZ)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C436](images/C436.jpg)

### C437 火星着陆

空背景加一个橙色圆，太简单，价值在动画。

[来源](https://codepen.io/mgitch/pen/PopJmL)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C437](images/C437.jpg)

### C438 纹身店门脸

画面很暗，几块平面矩形，太简单。

[来源](https://codepen.io/kjawhar15/pen/yqVKQE)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C438](images/C438.jpg)

### C439 小商店

店铺小图，图形少，平面，没有立体和光影。

[来源](https://codepen.io/sashatran/pen/pRKKrw)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C439](images/C439.jpg)

### C440 遮阳棚咖啡店

画面完整，但是带描边的扁平插画，没有立体和光影，考查点少。

[来源](https://codepen.io/walickialbert/pen/eYBqbPa)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C440](images/C440.jpg)

### C441 店铺开门动画

线稿一直停在描线动画的中途，画面不完整；开门靠动画。

[来源](https://codepen.io/marianab/pen/XPOQaR)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C441](images/C441.jpg)

### C442 带塔楼的房子

平面插画，画得小、细节少，篮球架和房子没有立体关系。

[来源](https://codepen.io/sowmyaseshadri/pen/KBeEZd)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C442](images/C442.jpg)

### C443 书架四本书

四本书的封面是外部图片，云端打不开，只剩四块空白。

[来源](https://codepen.io/ekfuhrmann/pen/OJmRVPj)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C443](images/C443.jpg)

### C444 书堆架子

平面小图，占画面很小，图形少。

[来源](https://codepen.io/annampawl/pen/rNJjowd)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C444](images/C444.jpg)

### C445 书架格子

八本书的封面都是外部图片，云端打不开，只剩空白框。

[来源](https://codepen.io/pabletos/pen/BeWeQr)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C445](images/C445.jpg)

### C446 彩色书脊

十条竖直色块加文字，太简单；立体效果只在悬停动画里。

[来源](https://codepen.io/martinschaer/pen/ngejWy)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C446](images/C446.jpg)

### C447 书架一排书

平面小图，和 C444 同一作者、同一画法，图形少。

[来源](https://codepen.io/annampawl/pen/xxYgMXb)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C447](images/C447.jpg)

### C448 三维书本展示页

商品卡片版式，封面图案缺失，翻书靠外部脚本。

[来源](https://codepen.io/austinkregel/pen/nqJVaW)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C448](images/C448.jpg)

### C449 图片书架

八张图全是外部图片，云端打不开，页面空白。

[来源](https://codepen.io/limestreetlab/pen/ExVvWqN)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C449](images/C449.jpg)

### C450 黄色三维城市

十几个同色方盒子，没有窗户和细节，太简单。

[来源](https://codepen.io/mutukrish/pen/DrmxzJ)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C450](images/C450.jpg)

### C451 三维文字塔

只有一列很小的彩色字母，内容少。

[来源](https://codepen.io/Kuranes/pen/nEMBJL)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C451](images/C451.jpg)

### C452 旋转的 CSS 立体标志

单个词的立体标志，侧面看不出内容，价值在旋转动画。

[来源](https://codepen.io/amit_sheen/pen/QWMddVB)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C452](images/C452.jpg)

### C453 空房间三维视角

空房间只有几块渐变墙面，内容少；看点是跟着指针转头。

[来源](https://codepen.io/ivorjetski/pen/JjYOvvP)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C453](images/C453.jpg)

### C454 三维走廊

几块灰色平面，没有细节，太简单。

[来源](https://codepen.io/gtolan/pen/NEPWZa)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C454](images/C454.jpg)

### C455 霓虹三维客厅

画面很强，但是别人作品的转发副本，不是原作者发布；电视和两张海报是马里奥、生化危机的外部图片，真实品牌内容。

[来源](https://codepen.io/kunal7216/pen/OJaNavY)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C455](images/C455.jpg)

### C456 线框层叠人像

四十个线框层持续转动，形状没有规律，没法用文字说清。

[来源](https://codepen.io/thebabydino/pen/wvbWYyd)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C456](images/C456.jpg)

### C457 扁平工作台

来源排版坏了，默认画面只剩左侧一列小点。

[来源](https://codepen.io/EvanLevesque/pen/MwoZBE)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C457](images/C457.jpg)

### C458 工具箱开关

主体在画面外，默认几乎空白，靠动画出现。

[来源](https://codepen.io/Twintails/pen/bNawJL)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C458](images/C458.jpg)

### C459 九只扁平动物

每只都是小图标，平面、互不相关，像图标合集。

[来源](https://codepen.io/ashleynolan/pen/mdxBpZ)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C459](images/C459.jpg)

### C460 树林小动物

大色块平面插画，图形粗糙，太简单。

[来源](https://codepen.io/Shruti-Ag/pen/rEgNNv)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C460](images/C460.jpg)

### C461 蒙娜丽莎像素画

用 24 万字符的阴影点阵拼出照片，形状没法用文字说清；是真实名画。

[来源](https://codepen.io/jaysalvat/pen/kazzOj)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C461](images/C461.jpg)

### C462 街机柜正面

平面正面图，画面缩在顶部，作者说明文字占主要位置；街机题材已有同类。

[来源](https://codepen.io/gilsjhonny/pen/xqjKzg)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C462](images/C462.jpg)

### C463 手柄（浅灰）

正面平面手柄，按键少、光影弱，图形少。

[来源](https://codepen.io/Illusion/pen/dopjOx)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C463](images/C463.jpg)

### C464 吃豆人街机

描边扁平插画，主角是吃豆人，真实游戏形象。

[来源](https://codepen.io/baumannzone/pen/OJWddaa)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C464](images/C464.jpg)

### C465 PS4 手柄

画得细，但完整复刻索尼手柄并带 PS 标志，真实品牌是画面主体。

[来源](https://codepen.io/khr2003/pen/MxyyMN)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C465](images/C465.jpg)

### C466 任天堂手柄

SUPER NINTENDO 标志和机身是真实品牌，且标志在画面正中。

[来源](https://codepen.io/melanieseltzer/pen/WMqEgB)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C466](images/C466.jpg)

### C467 红白机手柄

平面小图，图形少；复刻真实品牌产品。

[来源](https://codepen.io/joshbader/pen/RNZWqo)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C467](images/C467.jpg)

### C468 绿色地铁

平面侧视图，只有重复的车窗车门，看点是行驶动画。

[来源](https://codepen.io/mo-ro/pen/JeOBeb)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C468](images/C468.jpg)

### C469 地铁线路圆标

一排带字母的彩色圆，太简单。

[来源](https://codepen.io/CeBk/pen/XKoOVL)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C469](images/C469.jpg)

### C470 火车小游戏

完整的小游戏，4 万多字符脚本，操作多、画面随游戏变化，没法按状态评测。

[来源](https://codepen.io/ghostreef/pen/ZXjqJO)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C470](images/C470.jpg)

### C471 玩具小火车

图标大小的平面火车，图形少，看点是行驶动画。

[来源](https://codepen.io/mr_alien/pen/zvvapo)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C471](images/C471.jpg)

### C472 铁轨小火车

和 C471 同一幅图的改版。

[来源](https://codepen.io/marvindanig/pen/avLRJz)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C472](images/C472.jpg)

### C473 旧报纸版式

报纸分栏版式，常见做法，模型不看图也会写。

[来源](https://codepen.io/katrienc/pen/PoYbGBd)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C473](images/C473.jpg)

### C474 首字下沉报纸

报纸分栏版式，常见做法。

[来源](https://codepen.io/shivani0805/pen/OJKrreB)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C474](images/C474.jpg)

### C475 新闻网站模板

报纸网站版式，常见做法，图片位是空框。

[来源](https://codepen.io/Ahmod-Musa/pen/yyYvaME)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C475](images/C475.jpg)

### C476 多栏演讲稿

多栏文字，太简单；正文是乔布斯演讲稿原文。

[来源](https://codepen.io/kirkegaard/pen/obraNa)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C476](images/C476.jpg)

### C477 CodePen 时报

报纸网格版式，常见做法；页面长 2100 多像素，图片是外部的。

[来源](https://codepen.io/oliviale/pen/BaoXOOP)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C477](images/C477.jpg)

### C479 裁剪路径演示

主图是外部图片，打不开，只剩标题条。

[来源](https://codepen.io/kkhenriquez/pen/LxZPRW)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C479](images/C479.jpg)

### C480 绿色编织网格

同一个交叉图案反复平铺，单一重复；画面右侧还是空的。

[来源](https://codepen.io/Retsam/pen/vOBQxq)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C480](images/C480.jpg)

### C481 金属结球

单个元素叠出的金属纹理，明暗变化没有规律，没法用文字说清。

[来源](https://codepen.io/Steven-Tew/pen/NWNVPdB)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C481](images/C481.jpg)

### C482 彩虹三叶结

一百多个小段拼成的细线结，尺寸很小，看点是旋转。

[来源](https://codepen.io/Calada2/pen/rNQeRXG)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C482](images/C482.jpg)

### C483 凯尔特十字

一个黑色十字图形，太简单，像墓碑。

[来源](https://codepen.io/zain/pen/DqzxNG)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C483](images/C483.jpg)

### C484 编织圆环字标

一个小圆环加一个词，太简单。

[来源](https://codepen.io/uniphil/pen/nLJZyZ)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C484](images/C484.jpg)

### C485 咖啡机和菜单

平面大色块，图形少；咖啡机已收更细的 case-425。

[来源](https://codepen.io/vanessaFayard/pen/vYMXbJR)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C485](images/C485.jpg)

### C487 棕色意式咖啡机

平面小图；咖啡机已收 case-425。

[来源](https://codepen.io/Coding-Artist/pen/MBZyQv)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C487](images/C487.jpg)

### C488 描边咖啡机

描边图标，看点是十几段动画；咖啡机已收 case-425。

[来源](https://codepen.io/jtrancozo/pen/MeBgxv)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C488](images/C488.jpg)

### C489 圆框咖啡机图标

几个色块组成的图标，太简单。

[来源](https://codepen.io/comehope/pen/rKPLMW)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C489](images/C489.jpg)

### C490 圣诞雪花球（未完成）

标题写着未完成，主图是外部图片，打不开；页面高一万像素。

[来源](https://codepen.io/Pushedskydiver/pen/KyYwKa)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C490](images/C490.jpg)

### C491 壁炉火焰

画面几乎全黑，只有一圈红线，火焰图片打不开。

[来源](https://codepen.io/matt-cannon/pen/QwNzZBJ)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C491](images/C491.jpg)

### C492 雪夜两棵树

雪花由脚本画在画布上持续变化；其余只有两棵树和两块底色。

[来源](https://codepen.io/jasontyler/pen/rQgmqM)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C492](images/C492.jpg)

### C493 圣诞小木屋和雪人

雪花随机、对话框自动说话；木屋和树是简单色块拼贴，层次粗糙。

[来源](https://codepen.io/ddietle/pen/YpEbLy)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C493](images/C493.jpg)

### C495 星空雪花球

玻璃球里的雪点来自外部图片，球体本身只有一层渐变。

[来源](https://codepen.io/qlc2022/pen/wvPXYYE)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C495](images/C495.jpg)

### C496 天气卡片（东京）

常见的天气卡片版式，背景依赖照片。

[来源](https://codepen.io/P0IW/pen/zYyzQem)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C496](images/C496.jpg)

### C497 天气应用

数据来自实时接口，默认是空框。

[来源](https://codepen.io/casy/pen/RZqoJW)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C497](images/C497.jpg)

### C498 天气动画卡片

1.5 万字符脚本实时生成雨雪云，持续变化，没法按状态评测。

[来源](https://codepen.io/ste-vg/pen/Gqakbo)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C498](images/C498.jpg)

### C499 天气卡片（巴黎）

常见的天气卡片版式，和 C496 几乎一样。

[来源](https://codepen.io/Call_in/pen/pMYGbZ)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C499](images/C499.jpg)

### C500 三层悬浮等轴板

三层色块加几个字，图形少，太简单。

[来源](https://codepen.io/ykadosh/pen/RwKpKGM)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C500](images/C500.jpg)

### C502 手机应用动画

尺寸很小的灰色手机轮廓，看点是动画。

[来源](https://codepen.io/boris-graeff/pen/XRgNWb)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C502](images/C502.jpg)

### C503 倾斜手机样机

手机屏幕图是外部图片，打不开，只剩一片黑影。

[来源](https://codepen.io/micahblu/pen/nEMLyO)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C503](images/C503.jpg)

### C504 钢琴键盘网页

只有一排平铺的琴键和文字；三维电子琴已收 case-422。

[来源](https://codepen.io/cawoelk/pen/GJpMdE)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C504](images/C504.jpg)

### C505 平面钢琴键

黑白长条，太简单。

[来源](https://codepen.io/enteleform/pen/PepqYV)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C505](images/C505.jpg)

### C506 字母乐器键盘

排版错位、按键重叠，图片打不开。

[来源](https://codepen.io/DezHpen/pen/YaEPYe)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C506](images/C506.jpg)

### C508 MIDI 键盘

尺寸很小，琴键平面；电子琴已收 case-422。

[来源](https://codepen.io/creativenauts/pen/MWzbxmL)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C508](images/C508.jpg)

### C509 康定斯基《向上》

复刻真实画作，答案能搜到；平面色块。

[来源](https://codepen.io/alvaromontoro/pen/zYpMZam)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C509](images/C509.jpg)

### C510 蒙德里安画框

六个色块加黑线，太简单；复刻真实画作。

[来源](https://codepen.io/robleto/pen/OJxKZjE)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C510](images/C510.jpg)

### C511 蒙德里安构图二号

和 C510 同一幅画，太简单。

[来源](https://codepen.io/indi/pen/nbgdex)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C511](images/C511.jpg)

### C512 扑克牌牌桌

牌面花纹来自外部图片，页面较长，牌堆靠悬停展开。

[来源](https://codepen.io/cmbirk/pen/DJwrmv)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C512](images/C512.jpg)

### C513 整副扑克牌平铺

五十多张牌重复排列，页面高五千多像素，难点单一。

[来源](https://codepen.io/studiochris/pen/BVMWNj)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C513](images/C513.jpg)

### C514 发牌原型

四块橄榄色卡片加文字，太简单。

[来源](https://codepen.io/Souji/pen/JJwJMB)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C514](images/C514.jpg)

### C515 卡片堆

几张文字卡片叠在底部，主体在画面外。

[来源](https://codepen.io/miroot/pen/YXpOGG)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C515](images/C515.jpg)

### C517 四折纸

一张带折痕的方纸，图形少，看点是折叠动画。

[来源](https://codepen.io/jessenwells/pen/pJPbBR)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C517](images/C517.jpg)

### C518 三折宣传册

封面图片打不开，只剩两块色块。

[来源](https://codepen.io/CodeLlama/pen/mdOWXPg)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C518](images/C518.jpg)

### C519 折角便签

一张折一个角的白纸，常见做法，太简单。

[来源](https://codepen.io/muhamidelsayed/pen/rjyMaM)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C519](images/C519.jpg)

### C520 地图折叠卡片

地图是外部图片，打不开，只剩灰框和三个按钮。

[来源](https://codepen.io/nDav/pen/YyJvNN)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C520](images/C520.jpg)

### C521 FOLDED 折叠字

一个词的折叠效果，层次少；立体字已收 case-416。

[来源](https://codepen.io/mandymichael/pen/qmVmBz)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C521](images/C521.jpg)

### C522 折叠地图

三折的地图小图，看点是悬停展开和点击缩放，图形少。

[来源](https://codepen.io/jgx/pen/kGoBLx)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C522](images/C522.jpg)

### C523 折纸手风琴菜单

四条带标题的黑色长条，图片是外部的，看点是展开动画。

[来源](https://codepen.io/paweltar/pen/EyVrmm)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C523](images/C523.jpg)

### C524 TEXT 切割字

一个词切成上下两半，太简单。

[来源](https://codepen.io/henrik-boye-mortensen/pen/BGLNgR)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C524](images/C524.jpg)

### C525 选鸡尾酒

酒杯只有几层灰白渐变，图形少；高脚杯已收更细的 case-452。

[来源](https://codepen.io/kosakk/pen/GRRNbrO)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C525](images/C525.jpg)

### C526 三杯饮料

平面小图标，图形少。

[来源](https://codepen.io/yuhomyan/pen/gOPPgQj)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C526](images/C526.jpg)

### C527 鸡尾酒派对标志

图标大小的平面图，图形少。

[来源](https://codepen.io/lenasta92579651/pen/WNQzQGP)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C527](images/C527.jpg)

### C528 两杯粉色鸡尾酒

平面描边小图标，图形少。

[来源](https://codepen.io/cwillycs/pen/Pzopox)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C528](images/C528.jpg)

### C529 马天尼杯

一个小杯子，三四个图形，太简单。

[来源](https://codepen.io/limitlis/pen/OJXNdz)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C529](images/C529.jpg)

### C531 落地页首屏

常见落地页，人物图片缺失。

[来源](https://codepen.io/kenoldb/pen/dyPjamb)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C531](images/C531.jpg)

### C532 应用落地页

常见落地页，图片全部打不开。

[来源](https://codepen.io/mlnchkdv/pen/oNObKQE)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C532](images/C532.jpg)

### C533 网站落地页

标题加按钮的常见落地页，太简单。

[来源](https://codepen.io/chrismcdonald/pen/yLmWmwv)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C533](images/C533.jpg)

### C534 锯齿时间线

文字段落加折线边框，太简单。

[来源](https://codepen.io/bryanapplegate/pen/JjNNVgO)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C534](images/C534.jpg)

### C535 信息图路线图

页面长 2200 像素，重复的胶囊条，图标是外部的，是常见信息图。

[来源](https://codepen.io/kaped25/pen/GRBENRM)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C535](images/C535.jpg)

### C536 圆点时间线

圆图是外部图片，打不开；依赖 Bootstrap。

[来源](https://codepen.io/n402/pen/VBomQa)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C536](images/C536.jpg)

### C537 蛇形路线图

重复的紫色方块加虚线，页面高五千多像素，样式单调。

[来源](https://codepen.io/gargool/pen/yLgzaQN)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C537](images/C537.jpg)

### C538 弯曲时间线

六张小卡片加半圆连接线，平面，难点少。

[来源](https://codepen.io/kira-code/pen/qBopOzR)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C538](images/C538.jpg)

### C539 折线时间线

三个小框加折线，未完成。

[来源](https://codepen.io/mdennisa/pen/OJoXKy)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C539](images/C539.jpg)

### C540 等轴柱状图

六根方柱加标注线，图形少；三维柱状图已收 case-434。

[来源](https://codepen.io/macbruker/pen/ZKzQxL)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C540](images/C540.jpg)

### C541 透明柱状图

半透明绿色柱子排成一行，难点单一；三维柱状图已收 case-434。

[来源](https://codepen.io/TimRuby/pen/DGYoYz)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C541](images/C541.jpg)

### C542 三维动画柱状图

云端打开是空白，画面全靠 2 万字符脚本。

[来源](https://codepen.io/unframework/pen/XyayoM)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C542](images/C542.jpg)

### C543 三维网格柱状图

五根柱子持续升降和转动，静止画面里大半在黑暗中。

[来源](https://codepen.io/thebabydino/pen/jqoQOO)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C543](images/C543.jpg)

### C545 等轴社交图标

五个小方块加平台图标，太简单，看点是悬停抬起。

[来源](https://codepen.io/crianbluff/pen/qBOmoYO)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C545](images/C545.jpg)

### C546 青海波纹样

单一纹样平铺，太简单。

[来源](https://codepen.io/gitsushi/pen/RwbGWrR)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C546](images/C546.jpg)

### C547 日本纹样

云端打开是空白。

[来源](https://codepen.io/dudleystorey/pen/QbzgpO)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C547](images/C547.jpg)

### C548 深色青海波

单一纹样平铺，对比度很低，几乎看不清。

[来源](https://codepen.io/joosts/pen/GReXqgb)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C548](images/C548.jpg)

### C549 影院座位

同一个红色椅子重复近百次，难点单一。

[来源](https://codepen.io/Hepp/pen/NWqwWje)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C549](images/C549.jpg)

### C550 影院选座

常见的选座小练习，小方块重复。

[来源](https://codepen.io/christopherdalziel/pen/oNbejoW)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C550](images/C550.jpg)

### C551 影院银幕和座椅

一块灰幕加六个椅背，图形少。

[来源](https://codepen.io/boydenyubin/pen/abRMZoE)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C551](images/C551.jpg)

### C552 影院选座表格

默认样式的表单和复选框，太简单。

[来源](https://codepen.io/guzior/pen/KKwvGry)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C552](images/C552.jpg)

### C553 科幻线框电脑

几条青色线框，图形少，文字逐字打出。

[来源](https://codepen.io/usde/pen/QKWPjd)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C553](images/C553.jpg)

### C554 科幻绿色面板

几条绿线加两行字，太简单。

[来源](https://codepen.io/jayramoliya/pen/zxYWovb)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C554](images/C554.jpg)

### C555 科幻黄色面板

几个线框加文字，图形少。

[来源](https://codepen.io/inVoltag/pen/ZPwdoP)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C555](images/C555.jpg)

### C556 星舰控制台

画面大半是空的星空，内容靠动画依次出现；日期实时变化。

[来源](https://codepen.io/Dawsony/pen/wozMPV)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C556](images/C556.jpg)

### C557 科幻界面组件集

组件说明页，条目多、每个都简单，背景图打不开。

[来源](https://codepen.io/Heavybrush/pen/wryYYr)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C557](images/C557.jpg)

### C560 拱窗和绿植

扁平插画，叶子是不规则曲线，没法用文字说清。

[来源](https://codepen.io/tannerdolby/pen/ZEWKEvR)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C560](images/C560.jpg)

### C561 办公室房间

扁平插画，物件多但没有立体和光影，宽屏时右侧断开。

[来源](https://codepen.io/raaghavmehta17/pen/JjNGwXP)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C561](images/C561.jpg)

### C562 旅行应用卡片

照片全部打不开，只剩灰框。

[来源](https://codepen.io/dbilgili/pen/EbZepr)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C562](images/C562.jpg)

### C563 城市旅行卡片

一张照片加文字，主体是外部照片。

[来源](https://codepen.io/daiquiri/pen/yMpWBy)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C563](images/C563.jpg)

### C564 酒店预订网格

六张照片卡片，常见版式，主体是外部照片。

[来源](https://codepen.io/rouzaliyana/pen/WBzLGX)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C564](images/C564.jpg)

### C565 酒店管理后台

常见后台面板，图表画在画布上，头像图片缺失。

[来源](https://codepen.io/Surfy971/pen/dywYoay)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C565](images/C565.jpg)

### C566 旅行网站模板

整站长页 4300 多像素，图片打不开。

[来源](https://codepen.io/nasim97/pen/KKMJgrR)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C566](images/C566.jpg)

### C567 毛玻璃数据面板

常见后台面板，1.6 万字符脚本驱动持续动画。

[来源](https://codepen.io/themrsami/pen/OPVBzNX)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C567](images/C567.jpg)

### C568 液态玻璃组件库

页面高一万一千多像素，组件说明站，体量过大。

[来源](https://codepen.io/Margarita-the-solid/pen/NPRPBjd)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C568](images/C568.jpg)

### C569 足球数据面板

常见后台面板，依赖外部 Tailwind 脚本，球队图标打不开。

[来源](https://codepen.io/nimafadaei/pen/ZYbLPVe)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C569](images/C569.jpg)

### C570 管理后台

常见后台面板，图表画在画布上。

[来源](https://codepen.io/themustafaomar/pen/jLMPKm)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C570](images/C570.jpg)

### C571 后台色块布局

几块纯色方块，未完成，太简单。

[来源](https://codepen.io/swashcap/pen/xqdXjw)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C571](images/C571.jpg)

### C572 四种质感卡片

四张小卡片，图形少，背景纹理是外部图片。

[来源](https://codepen.io/capncapes/pen/YzrezWv)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C572](images/C572.jpg)

### C573 甘特图

表格加圆角色条，常见做法。

[来源](https://codepen.io/ph1p/pen/JBBjNy)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C573](images/C573.jpg)

### C574 课程表网格

七八个渐变方块填进表格，太简单。

[来源](https://codepen.io/Yuvaraj/pen/JVbmaG)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C574](images/C574.jpg)

### C575 XP 桌面

复刻微软系统界面，真实品牌；图标图片打不开。

[来源](https://codepen.io/brundolf/pen/wzMWdy)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C575](images/C575.jpg)

### C576 Windows 10 桌面

复刻微软系统界面，真实品牌；图标是外部图片。

[来源](https://codepen.io/gcazin/pen/bKbMQW)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C576](images/C576.jpg)

### C577 Windows 95 桌面

复刻微软系统界面，真实品牌；图标打不开。

[来源](https://codepen.io/kyla-burgess/pen/NWGrxXX)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C577](images/C577.jpg)

### C578 Windows 95 窗口

只有一个窗口和纯色底，太简单；真实品牌。

[来源](https://codepen.io/goodegg123/pen/gZJZYX)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C578](images/C578.jpg)

### C579 Windows 95 完整桌面

25 万字符的完整系统模拟，操作太多；真实品牌。

[来源](https://codepen.io/gabriellewee/pen/MWqRZzp)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C579](images/C579.jpg)

### C580 Windows 98 显示属性

复刻微软系统界面，真实品牌；图标是外部图片。

[来源](https://codepen.io/kfalencik/pen/qvKVOy)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C580](images/C580.jpg)

### C581 Windows 7 桌面

背景和图标全部打不开，几乎空白。

[来源](https://codepen.io/jsadmin/pen/dgqNaN)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C581](images/C581.jpg)

### C582 金色蜂窝网格

同一个六边形重复排列，图片没有加载，太简单。

[来源](https://codepen.io/Rafiozoo/pen/NyMZRy)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C582](images/C582.jpg)

### C583 紫底蜂窝网格

和 C582 同一作者、同一布局。

[来源](https://codepen.io/Rafiozoo/pen/wxpdov)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C583](images/C583.jpg)

### C584 暗色蜂窝卡片

五张文字卡片，对比度极低，蜂窝纹只在悬停时出现。

[来源](https://codepen.io/Joanverhulst/pen/OJBbbbd)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C584](images/C584.jpg)

### C585 粉色蜂窝

六边形重复排列，太简单。

[来源](https://codepen.io/ojack/pen/jOVQMz)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C585](images/C585.jpg)

### C586 蜂窝图片墙

图片全部没有加载，只剩标题。

[来源](https://codepen.io/alittleredpanda/pen/qxxZbW)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C586](images/C586.jpg)

### C587 环形菜单

尺寸小、对比度低；环形菜单已收 case-435。

[来源](https://codepen.io/lenymo/pen/rwmBGq)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C587](images/C587.jpg)

### C590 扭索花纹

画在画布上，线条由滑杆参数生成。

[来源](https://codepen.io/enxaneta/pen/jPmrMO)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C590](images/C590.jpg)

### C591 珊瑚色银行卡

画得细，但卡面是真实银行和发卡组织标志，写着真实姓名。

[来源](https://codepen.io/FilipVitas/pen/ddLVZx)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C591](images/C591.jpg)

### C593 一美元纸币

图案由脚本取外部图片生成，云端只剩一块浅黄色。

[来源](https://codepen.io/alvaromontoro/pen/zYvoVQw)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C593](images/C593.jpg)

### C594 爱尔兰银行卡

真实银行标志是主体，芯片等图片打不开。

[来源](https://codepen.io/jamesdelaneyie/pen/dYVOgz)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C594](images/C594.jpg)

### C595 小邮票

一张锯齿边小票加一行字，太简单。

[来源](https://codepen.io/yoksel/pen/nXvNEy)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C595](images/C595.jpg)

### C596 明信片联系表单

常见表单版式，图片缺失。

[来源](https://codepen.io/BudBud/pen/aOMKjw)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C596](images/C596.jpg)

### C597 手写明信片

一张白卡加手写字和表单，图形少。

[来源](https://codepen.io/MetalEscape/pen/vLvBmR)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C597](images/C597.jpg)

### C598 城市明信片

一张外部照片加标题，太简单。

[来源](https://codepen.io/a-type/pen/LQzNLz)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C598](images/C598.jpg)

### C599 四张花纹邮票

四张同样的邮票，难点只有平铺底纹，图形少。

[来源](https://codepen.io/navah/pen/qBbJyrd)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C599](images/C599.jpg)

### C600 维多利亚明信片

图片打不开，只剩一行字。

[来源](https://codepen.io/gomezisdan/pen/JGzjvL)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C600](images/C600.jpg)

### C601 海滩邀请卡

文字加一张照片，太简单。

[来源](https://codepen.io/craigsteele/pen/gvJbWB)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C601](images/C601.jpg)

### C602 明信片表单

默认样式的表单，图标打不开。

[来源](https://codepen.io/luisacode/pen/BKmgod)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C602](images/C602.jpg)

### C603 撕纸效果

主体是一张外链花朵照片，只有中间一条撕纸边是代码画的。第一遍云端没画出来，后来才看到画面。

[来源](https://codepen.io/wakana-k/pen/PogJKxX)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900，加长等待后重拍

![C603](images/C603.jpg)

### C604 撕纸照片墙

主体是外部照片，撕边由外部脚本生成。

[来源](https://codepen.io/wakana-k/pen/ExJEvor)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C604](images/C604.jpg)

### C605 撕纸和胶带

纸上的图片在外部网站，云端打不开，只剩标题和两条黄胶带。

[来源](https://codepen.io/brunorcunha/pen/ExgEoRa)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900，加长等待后重拍

![C605](images/C605.jpg)

### C606 剪贴簿时间线

长页 3400 像素，图片打不开，只剩零散文字条。

[来源](https://codepen.io/josscodes/pen/zYyVZZN)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C606](images/C606.jpg)

### C607 复印杂志效果

主体是真实剧集海报照片。

[来源](https://codepen.io/lynnandtonic/pen/YzwVJYp)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C607](images/C607.jpg)

### C608 撕纸边缘测试

测试页，几条锯齿线，边缘形状不规则。

[来源](https://codepen.io/mystyrust/pen/OJzaBoQ)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C608](images/C608.jpg)

### C609 黑衣人物海报

以真实电视剧《黑客军团》为主题，扁平人物。

[来源](https://codepen.io/athoug/pen/VERwLX)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C609](images/C609.jpg)

### C610 灰色机器人

默认方块拼成的机器人，图形粗糙，看点是抬手动画。

[来源](https://codepen.io/Elnuru/pen/wPWWVP)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C610](images/C610.jpg)

### C611 绿色机器人

平面图形少，看点是移动动画。

[来源](https://codepen.io/TomaszPieta/pen/yvRLMo)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C611](images/C611.jpg)

### C612 悬浮机器人

身体轮廓是不规则曲线，部分依赖外部图片，看点是漂浮动画。

[来源](https://codepen.io/zumwalt/pen/yyKOXR)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C612](images/C612.jpg)

### C613 圆框机器人头像

平面图标，图形少。

[来源](https://codepen.io/wanderingdev/pen/WNwVXBR)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C613](images/C613.jpg)

### C614 黄色机器人

平面矩形拼成，太简单。

[来源](https://codepen.io/richardstelmach/pen/wvRdmd)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C614](images/C614.jpg)

### C616 两个文字立方体

两个白色立方体，太简单；立方体题材已有很多。

[来源](https://codepen.io/snap/pen/ogXwdz)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C616](images/C616.jpg)

### C617 设备样机说明页

说明文档页，屏幕图片是外部的。

[来源](https://codepen.io/trevoreyre/pen/dvNwqG)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C617](images/C617.jpg)

### C618 多设备样机

平板和手机挤在左上角，屏幕图片打不开，全黑。

[来源](https://codepen.io/biernacki/pen/jLNEWQ)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C618](images/C618.jpg)

### C619 笔记本电脑样机

只有屏幕和底座，图形少；复刻真实品牌产品。

[来源](https://codepen.io/devindavid/pen/poeaxEb)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C619](images/C619.jpg)

### C620 小笔记本电脑

尺寸小，图形少，看点是开合动画。

[来源](https://codepen.io/nayeem-tanvir/pen/pooNXzQ)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C620](images/C620.jpg)

### C621 手机线框

几条细线的手机轮廓，太简单。

[来源](https://codepen.io/cbrett/pen/bNwVEX)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C621](images/C621.jpg)

### C622 黄色唱片机

画面不错，但唱盘、旋钮都平，屏幕内容要音频；唱片机已有 case-314。

[来源](https://codepen.io/Nijikokun/pen/wvJVqXg)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C622](images/C622.jpg)

### C623 绿色唱片机

平面小图；唱片机已有 case-314。

[来源](https://codepen.io/dmaaus/pen/QWNLJXY)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C623](images/C623.jpg)

### C624 木色唱片机

平面小图；唱片机已有 case-314。

[来源](https://codepen.io/spaceham/pen/AXvQBg)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C624](images/C624.jpg)

### C626 唱片播放器界面

唱片盘面是外部图片，整体是常见的播放器卡片。

[来源](https://codepen.io/joshbader/pen/GqXbVZ)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C626](images/C626.jpg)

### C628 DJ 混音台

画面大半接近全黑，两个唱盘几乎看不见，文字很小。

[来源](https://codepen.io/Avoloch/pen/azbvQev)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C628](images/C628.jpg)

### C629 黑胶播放页

一张大唱片加标题，图形少，要接外部音乐服务。

[来源](https://codepen.io/sidiousvic/pen/bjEwJB)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C629](images/C629.jpg)

### C630 合成波夜景

星星随机生成，标题字体在云端打不开，换字体后画面不同；大字是主体。

[来源](https://codepen.io/Sam_sh/pen/QWMGyJj)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C630](images/C630.jpg)

### C631 棕榈日落

平面风景，棕榈叶是不规则曲线，没法用文字说清。

[来源](https://codepen.io/alegabo93/pen/ZEEYdjP)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C631](images/C631.jpg)

### C632 热带海滩

平面风景，棕榈叶不规则；页面高 1800 像素。

[来源](https://codepen.io/ava-s/pen/xxxOPvz)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C632](images/C632.jpg)

### C633 圆框日落

圆里几层渐变，太简单。

[来源](https://codepen.io/peterbrinck/pen/emwXBP)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C633](images/C633.jpg)

### C635 三维数字表

一百个数字格子加三个滑杆，太简单。

[来源](https://codepen.io/Bushmanov/pen/RwEGRe)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C635](images/C635.jpg)

### C636 台灯照影子

关灯时几乎全黑，灯和影子图形少；台灯已收 case-433。

[来源](https://codepen.io/Avoloch/pen/ZYbavKN)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C636](images/C636.jpg)

### C637 三维产品展示

长页 3000 像素，产品图片全部打不开。

[来源](https://codepen.io/damianocel/pen/pjdrWr)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C637](images/C637.jpg)

### C639 等轴红色方块

一个方块，太简单。

[来源](https://codepen.io/osublake/pen/JjjdJGz)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C639](images/C639.jpg)

### C640 等轴两栋房子

两个方盒子加几扇窗，图形少。

[来源](https://codepen.io/blokche/pen/ZogzEN)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C640](images/C640.jpg)

### C641 等轴立方体动画

两个灰色立方体，太简单。

[来源](https://codepen.io/snap/pen/MYwVeP)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C641](images/C641.jpg)

### C643 博朗计算器

完整复刻真实品牌产品，标志图片打不开；计算器已有同类 case-427。

[来源](https://codepen.io/ricominten/pen/bWamKo)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C643](images/C643.jpg)

### C644 拟物计算器

外部样式打不开，只剩一列字符。

[来源](https://codepen.io/no_stack_dub_sack/pen/KMbYaa)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C644](images/C644.jpg)

### C645 拟物表单

一个输入框加按钮，太简单。

[来源](https://codepen.io/JS-Dev-the-solid/pen/WbbXKzK)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C645](images/C645.jpg)

### C646 新拟物小面板

几个很淡的凸起按钮，图形少；新拟物已收更完整的 case-450。

[来源](https://codepen.io/CAWeissen/pen/dyPWqLE)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C646](images/C646.jpg)

### C647 金融应用登录页

常见登录页，图形少。

[来源](https://codepen.io/sowg/pen/qBXjXoE)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C647](images/C647.jpg)

### C648 银行应用登录动画

默认只有一块紫色和几行字，内容靠指纹动画出现；含真实机构名。

[来源](https://codepen.io/kiyutink/pen/ddMdwm)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C648](images/C648.jpg)

### C649 手机锁屏

手机边框加时间，图形少。

[来源](https://codepen.io/ankeshp03/pen/NWxwEqj)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C649](images/C649.jpg)

### C650 航海主题网页

长段文字的网页，插图很小。

[来源](https://codepen.io/KPCodes/pen/XNpvLK)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C650](images/C650.jpg)

### C651 潜水艇过渡动画

潜水艇图片打不开，只剩一片蓝色。

[来源](https://codepen.io/abbeyjfitzgerald/pen/WpxVJW)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C651](images/C651.jpg)

### C652 蓝色潜水艇

图形少，看点是移动动画。

[来源](https://codepen.io/sujayraaj/pen/LZMNrR)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C652](images/C652.jpg)

### C653 帆船动画

图片打不开，页面空白。

[来源](https://codepen.io/daniel-j-leblanc/pen/mjBRPw)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C653](images/C653.jpg)

### C654 帆船

云端打开是空白。

[来源](https://codepen.io/devben/pen/xxPzMx)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C654](images/C654.jpg)

### C655 红色复古电视

画得细，但屏幕正中是 YouTube 标志，真实品牌是主体，还有作者推广条。

[来源](https://codepen.io/manz/pen/MWoRMja)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C655](images/C655.jpg)

### C657 雪花屏老电视

电视很小，屏幕雪花是脚本在画布上不停随机生成的，定不成一帧；去掉后太简单。第一遍云端没画出来，后来才看到画面。

[来源](https://codepen.io/daniellatodd/pen/GjjJZX)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900，加长等待后重拍

![C657](images/C657.jpg)

### C658 房间里的老电视

很有立体感，但砖墙、地板、木纹五张贴图都在一个打不开的网站上，云端只剩白墙，不是作者原来的画面。

[来源](https://codepen.io/carlneubert/pen/QWWopoK)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C658](images/C658.jpg)

### C659 拨盘电话

只有一个平面拨号盘和一组默认按钮，图形少。

[来源](https://codepen.io/justinspradlin/pen/nKdvrW)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C659](images/C659.jpg)

### C660 老电视改版

和 C658 是同一作品的改版，贴图同样打不开。

[来源](https://codepen.io/Doron_B/pen/ZWOxaN)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C660](images/C660.jpg)

### C662 铜色口红

质感不错，但只有三段渐变柱体，图形少。

[来源](https://codepen.io/ellie_html/pen/OJyxeMK)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C662](images/C662.jpg)

### C663 紫色药瓶

主体缩在左下角，其余大面积空白，看点是气泡动画。

[来源](https://codepen.io/ChibiBeckyG/pen/Kzmyyg)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C663](images/C663.jpg)

### C664 粉色口红

单个小物件，图形少，看点是颜色循环变化。

[来源](https://codepen.io/reaganhenke/pen/MLyjGK)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C664](images/C664.jpg)

### C665 暗色便当格

常见的便当格卡片版式，对比度低。

[来源](https://codepen.io/Jiironimo/pen/pvNoNPZ)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C665](images/C665.jpg)

### C666 便当格模板

四个灰框，太简单。

[来源](https://codepen.io/Julie-Delort/pen/NWmVQQd)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C666](images/C666.jpg)

### C667 彩色便当格

十几个纯色方块，太简单。

[来源](https://codepen.io/camilo-micheletto/pen/YzBYPvv)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C667](images/C667.jpg)

### C668 便当格个人页

整站长页 4500 多像素，图片打不开。

[来源](https://codepen.io/abhishek-bhardwaj/pen/QWYOxOv)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C668](images/C668.jpg)

### C669 运动数据便当格

几张文字卡片，常见版式，右侧溢出。

[来源](https://codepen.io/batuakyr07/pen/zYeEoGJ)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C669](images/C669.jpg)

### C671 打印进度

和已入库的 case-321 同一作者、同一台打印机，题材重复；要填图片网址才能打印。

[来源](https://codepen.io/jh3y/pen/VwpXMdV)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C671](images/C671.jpg)

### C672 红色卡通烤面包机

平面描边图标，图形少；烤面包机已收 case-443。

[来源](https://codepen.io/TWAIN/pen/rjQNpJ)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C672](images/C672.jpg)

### C674 扁平厨房

平面描边插画，柜门抽屉重复，没有立体和光影。

[来源](https://codepen.io/cbdinu/pen/wKpebb)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C674](images/C674.jpg)

### C675 红色面包店

平面插画，细节不少但没有立体和光影，看点是逐块搭建动画。

[来源](https://codepen.io/fox_hover/pen/bLeGME)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C675](images/C675.jpg)

### C676 飞机和广告牌

大色块平面插画，图形少。

[来源](https://codepen.io/AndrewAskins/pen/mdLOoN)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C676](images/C676.jpg)

### C677 航天飞机发射

平面插画，烟雾是一堆圆形，层次少。

[来源](https://codepen.io/frytyler/pen/AgpWdG)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C677](images/C677.jpg)

### C678 太空飞船

平面小图，图形少，看点是飞行动画。

[来源](https://codepen.io/JDoe/pen/QxvgOZ)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C678](images/C678.jpg)

### C679 火箭升空

平面插画，和 C677 同类，看点是喷烟动画。

[来源](https://codepen.io/milessebesta/pen/KKzXRVW)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C679](images/C679.jpg)

### C680 新拟物温控器

只有一个旋钮和两组数字，图形少；要拖动旋钮才有变化。新拟物已收更完整的 case-450。

[来源](https://codepen.io/jkantner/pen/poeread)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C680](images/C680.jpg)

### C681 圆形温控器

复刻真实品牌产品，操作靠长按拖动，下面是一组调试控件。

[来源](https://codepen.io/dalhundal/pen/KpabZB)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C681](images/C681.jpg)

### C682 温控器手机卡片

和 C680 同类，图形更少。

[来源](https://codepen.io/rpmckenna/pen/dyoPXKb)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C682](images/C682.jpg)

### C683 智能家居面板

图标图片打不开，按钮都是空框；新拟物已收 case-450。

[来源](https://codepen.io/Qurel/pen/ZEGKbqx)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C683](images/C683.jpg)

### C685 三维棋盘盒

画面只有一块棋盘和木边，木纹是外部贴图；棋盘格重复，难点单一。

[来源](https://codepen.io/amit_sheen/pen/GRByvQe)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C685](images/C685.jpg)

### C686 大富翁棋盘

真实桌游品牌，版面和文字照搬。

[来源](https://codepen.io/johnnycopes/pen/yzQyMp)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C686](images/C686.jpg)

### C687 简易双陆棋盘

只有三角形和一列棋子，未完成，画面缩在左上角。

[来源](https://codepen.io/AdventureBear/pen/wBNaBP)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C687](images/C687.jpg)

### C688 双陆棋

棋盘画在画布上，是 3 万字符的完整游戏。

[来源](https://codepen.io/dzsobacsi/pen/LprKQo)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C688](images/C688.jpg)

### C689 拼字棋盘

真实桌游品牌，两百多个重复方格。

[来源](https://codepen.io/highplainsdrifter/pen/kvOBrm)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C689](images/C689.jpg)

### C690 拼字棋游戏

真实桌游品牌，两百多个重复方格。

[来源](https://codepen.io/iamogbz/pen/pwyEVm)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C690](images/C690.jpg)

### C691 大富翁棋盘（彩色）

真实桌游品牌，图标是外部图片。

[来源](https://codepen.io/orvilleChomer/pen/rNNJdoL)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C691](images/C691.jpg)

### C692 瑞士军刀

默认只有一个小红条，工具收在里面，图形少。

[来源](https://codepen.io/mattbeaudry/pen/ExvLZe)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C692](images/C692.jpg)

### C693 多功能钳

主体是外部图片。

[来源](https://codepen.io/webaniken/pen/dPmXqm)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C693](images/C693.jpg)

### C694 蓝色挂锁

一个图标，太简单。

[来源](https://codepen.io/jameshollingworth/pen/jGYwRb)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C694](images/C694.jpg)

### C695 三维发光键盘

键盘是重复方块，难点单一；三维键盘已有 case-253，题材重复；容器还带一圈调试白框。

[来源](https://codepen.io/peacefullatom/pen/jOEBOPg)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C695](images/C695.jpg)

### C696 深色三维键盘

默认是正面平放，看不出立体，要按按钮转动；键盘已有 case-253。

[来源](https://codepen.io/iAmDaniel02/pen/GXjprd)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C696](images/C696.jpg)

### C697 寿司卷木板

六个同样的寿司卷加一双筷子，图形少；木纹贴图打不开。

[来源](https://codepen.io/591010/pen/xaQYvE)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C697](images/C697.jpg)

### C698 寿司店回转台

和已收的几张室内插画相比层次平，盘子和窗格重复多；原本备选，做好后换下。

[来源](https://codepen.io/rjmr/pen/gQqaYr)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C698](images/C698.jpg)

### C699 寿司拼盘

平面小图标，尺寸小。

[来源](https://codepen.io/sashatran/pen/bgZVdm)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C699](images/C699.jpg)

### C700 早餐俯视图

平面小图标，尺寸小；餐桌俯视已收更细的 case-449。

[来源](https://codepen.io/Coding-Artist/pen/zVZydv)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C700](images/C700.jpg)

### C701 筷子夹三文鱼

单个小图，鱼肉纹理是不规则曲线。

[来源](https://codepen.io/laasrinadiaa/pen/vYGYWqZ)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C701](images/C701.jpg)

### C703 玻璃杯

一个梯形杯子，太简单。

[来源](https://codepen.io/limitlis/pen/ZEOWwZ)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C703](images/C703.jpg)

### C705 魔方（未打乱）

完整的魔方只露出橙、黄两面，没有转动层；魔方已收更难的 case-448。

[来源](https://codepen.io/harrymilnes/pen/VzGZjv)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C705](images/C705.jpg)

### C706 数字方块

默认只看到一面红底数字，要用下拉框换面。

[来源](https://codepen.io/jpoyard/pen/WRQqPz)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C706](images/C706.jpg)

### C707 卡片里的魔方

画面缩在顶部一张卡片里，看点是持续旋转；魔方已收 case-448。

[来源](https://codepen.io/thegreatercurve/pen/vXxvEb)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C707](images/C707.jpg)

### C709 黄色机票

真实航空公司名是主体，平面版式。

[来源](https://codepen.io/akinate/pen/ojpGqX)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C709](images/C709.jpg)

### C710 小提琴

琴身是不规则曲线，尺寸小，平面。

[来源](https://codepen.io/triciaakatz/pen/xdWPYx)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C710](images/C710.jpg)

### C712 棕色相机

单个元素画的小相机，尺寸小、细节比 case-451 少，题材重复。

[来源](https://codepen.io/adamtowle/pen/faBcw)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C712](images/C712.jpg)

### C713 粉色沙漏

很小的图标，图形少，看点是翻转动画。

[来源](https://codepen.io/MarvinVK/pen/MpPMwB)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C713](images/C713.jpg)

### C714 橙色热气球

平面小图，图形少。

[来源](https://codepen.io/okpalan86/pen/wvEzbKP)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C714](images/C714.jpg)

### C715 红白热气球

单个热气球，条纹加几层渐变，图形少。

[来源](https://codepen.io/pyxofy/pen/WNmaZyB)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C715](images/C715.jpg)

### C716 蓝色沙漏

小图标，图形少，看点是翻转动画。

[来源](https://codepen.io/ruppysuppy/pen/MWmjbNW)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C716](images/C716.jpg)

### C717 酒杯

四个图形，太简单。

[来源](https://codepen.io/fugees/pen/MWRYmM)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C717](images/C717.jpg)

### C718 红酒瓶

单个瓶子，几层渐变和一张标签，图形少。

[来源](https://codepen.io/aitchiss/pen/jOqVPyw)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C718](images/C718.jpg)

### C720 水族箱

几块纯色方块加三条小鱼，层次粗糙，看点是游动动画。

[来源](https://codepen.io/jcgilmore2/pen/PpaXxz)｜50 个新案例 C301–C720｜截图从左到右：默认画面，1280×900

![C720](images/C720.jpg)
