# 一棵谁都能往上挂东西的圣诞树

十万多个光点，全是 Python 一帧一帧算出来的，就一个文件。刚跑起来，树是暗的。你打几个字按回车，字就散成光飞上去，在树上重新拼好。每挂一样，灯带就往上多爬一圈。

![演示](demo.webp)

## 跑起来

电脑上要有 Python，3.10 以上。没有的话去 [python.org](https://www.python.org/downloads/) 装一个。

1. 下载 [tree.py](https://raw.githubusercontent.com/Jun-Rex/python-christmas-tree/main/tree.py)。浏览器直接打开了文字，就右键另存为。
2. 打开终端（Windows 叫 PowerShell），进到放文件的文件夹，输入这两行。

```sh
python3 -m pip install numpy pygame-ce
python3 tree.py
```

Windows 上把 `python3` 换成 `python`。装过 [uv](https://docs.astral.sh/uv/) 的，一句 `uv run tree.py` 就行。

一步都没做过也没关系。把 `tree.py` 发给你平时用的 AI，跟它说「带我把这个跑起来」。

## 怎么玩

- 直接打字，按回车挂上去。中文、英文、表情都行，一次最多十个字。
- 按住鼠标拖，能转着看。
- F11 全屏，Esc 退出。

也可以一开始就挂好。

```sh
python3 tree.py 小川 🎁 圣诞快乐
```

## 能学到什么

想看懂它，按这个顺序读 `tree.py`，文件里也是这么分段的。

| 哪一段 | 学什么 |
|---|---|
| 一、撒点 | 怎么用随机数和几行算式，让五万多个点长成一棵树 |
| 二、挂东西 | 怎么把一个字拆成一把点，树上的东西为什么只是一个列表 |
| 三、画一帧 | 立体的东西怎么转、怎么投到平的屏幕上，近大远小是怎么来的 |
| 四、冲洗 | 光晕怎么做。把画面缩小、抹开、再盖回来，电影里的泛光也是这个道理 |
| 五、跑起来 | 一个会动的窗口，怎么接住键盘和鼠标 |

改几个数看看会怎样。文件最上面的 `SPIN` 改成 2，树会转得飞快。`TURNS` 改成 12，灯带就绕十二圈。

## 为什么做它

1989 年圣诞节，[Python 的作者](https://www.python.org/doc/essays/foreword/)放假在家没什么事，写了 Python 的开头。后来大家不断往上加东西，它才长成今天的样子。这棵树也一样，欢迎拿去改。

代码由 Claude 写，Rex 出的主意。MIT 许可，随便用。
