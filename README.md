# 一棵用 Python 工具的名字长成的圣诞树

树上的叶子和松针，全是真的 Python 工具名，一共 544 个。刚跑起来是根光杆，树尖写着 1991，上面只有 Python 0.9.0。你打几个字按回车，挂上去，树就长七年。挂到第五样，长到 2026，星星亮起来。

树上还会结果子。每颗果子是拿这些工具干成的一件事，到了那年就熟。点开是一张圣诞卡片，养出它的那几片叶子会一起亮。

![演示](demo.webp)

## 跑起来

电脑上要有 Python，3.10 以上。没有的话去 [python.org](https://www.python.org/downloads/) 装一个。

1. 下载 [整个文件夹](https://github.com/Jun-Rex/python-christmas-tree/archive/refs/heads/main.zip)，解压。
2. 打开终端（Windows 叫 PowerShell），进到解压出来的文件夹，输入这两行。

```sh
python3 -m pip install -U numpy pygame-ce
python3 tree.py
```

Windows 上把 `python3` 换成 `python`。Linux 上中文显示成方块的话，再装一个中文字体，比如 `sudo apt install fonts-noto-cjk`。装过 [uv](https://docs.astral.sh/uv/) 的，一句 `uv run tree.py` 就行。

以前装过 `pygame` 的，先输入 `python3 -m pip uninstall -y pygame pygame-ce`，再从第一行做起。这两个会打架。

一步都没做过也没关系。把这个网页的地址发给你平时用的 AI，跟它说「带我把这个跑起来」。

## 怎么玩

- 直接打字，按回车挂上去。中文、英文、表情都行，一次最多十个字。挂多了，老的会转到树背后去。
- 点树上的果子看卡片，点「看原文」会打开出处。点旁边或者按 Esc 收起来。
- 按住鼠标拖，能转着看。
- F11 全屏，再按 Esc 退出。

也可以一开始就挂好。

```sh
python3 tree.py 小川 🎁 圣诞快乐
```

## 这棵树的意思

- **树桩上刻着 ABC。** 那是 Python 的作者以前做的一门语言，没火起来。他 1989 年圣诞放假[在家写 Python](https://www.python.org/doc/essays/foreword/)，好些想法就是从那儿来的。所以树是从老树桩里长出来的。
- **叶子是大伙儿写的工具。** 写得大的那些，名字后面跟着它第一次公开发布的年份。越老的越靠近树干，颜色越黄。
- **先有叶子，后有果子。** 八颗果子是星球大战前传 2、EVE、文明 4、Instagram、引力波、黑洞照片、AlphaFold 和 DeepSeek。Python 不是唯一的功臣，卡片上只写查得到出处的那部分。

## 能学到什么

| 文件 | 学什么 |
|---|---|
| `tree.py` 第一段 | 一棵树怎么用几行算式长出来，每根枝条怎么知道自己是哪年的 |
| `tree.py` 第二、三段 | 立体的东西怎么转、怎么投到平的屏幕上，光晕怎么做 |
| `tree.py` 第四段 | 一个会动的窗口，怎么接住键盘和鼠标 |
| `fruit.py` | 玻璃球和圣诞卡片，八颗果子的资料也在这儿 |
| `scenes.py` | 星空、飞船、金字塔，怎么全用算式画出来 |
| `letters.py` | 在不同的电脑上找到能用的字体，把字变成图 |
| `leaves.txt` | 叶子的名单，一行一年 |

改几个数看看会怎样。`tree.py` 里的 `STEP` 改成 1，挂一样就只长一年。在 `leaves.txt` 里加上你自己写的工具，树上就有它。

## 名单和图片从哪来

- 工具名取自 [PyPI](https://pypi.org/) 下载最多的那些，年份是 2026 年 12 月查的。PyPI 上老工具的记录不全，2013 年和以前的又对着各个项目自己的更新日志和公告核过一遍。改过名的，按现在这个名字算。发现哪个写错了，欢迎在 GitHub 上说一声。
- `black-hole.jpg` 是人类拍到的第一张黑洞照片，裁过边，来自[欧洲南方天文台](https://www.eso.org/public/images/eso1907a/)，署名 EHT Collaboration，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 许可。
- 别的图都是程序自己画的。
- 卡片上的话，出处在这儿。日期是上映、开服、发售或者对外公布的那天。

| 果子 | 出处 |
|---|---|
| 星球大战前传 2、文明 4 | [Python 官网收集的原话](https://www.python.org/about/quotes/) |
| EVE | [开服一周年公告](https://www.eveonline.com/news/view/happy-birthday-everyone)、[换到 Python 3 的公告](https://www.eveonline.com/news/view/the-move-to-python-3-begins) |
| Instagram | [当年的架构介绍](https://highscalability.com/the-instagram-architecture-facebook-bought-for-a-cool-billio/)、[1400 万用户时的介绍](https://highscalability.com/instagram-architecture-14-million-users-terabytes-of-photos/) |
| 引力波 | [LIGO 的新闻](https://www.ligo.caltech.edu/news/ligo20160211)、[NumPy 官网的介绍](https://numpy.org/case-studies/gw-discov/) |
| 黑洞照片 | [欧洲南方天文台的新闻](https://www.eso.org/public/news/eso1907/)、[NumPy 官网的介绍](https://numpy.org/case-studies/blackhole-image/) |
| AlphaFold | [诺贝尔奖的新闻稿](https://www.nobelprize.org/prizes/chemistry/2024/press-release/)、[代码仓库](https://github.com/google-deepmind/alphafold) |
| DeepSeek | [发布说明](https://api-docs.deepseek.com/news/news250120)、[V3 的代码仓库](https://github.com/deepseek-ai/DeepSeek-V3) |

代码由 Claude 写，Rex 出的主意。除了那张照片，都是 MIT 许可，随便用。
