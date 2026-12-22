# 一棵谁都能往上挂东西的圣诞树

用 Python 写的，就一个文件，两百来行，不用装别的。刚跑起来是一棵光秃秃的树，你打几个字，按回车，就挂上去了。每多挂一样，树就多亮一圈。

![演示](demo.gif)

## 跑起来

1. 电脑上要有 Python，3.8 以上都行。没有的话去 [python.org](https://www.python.org/downloads/) 装一个。
2. 下载 [tree.py](https://raw.githubusercontent.com/Jun-Rex/python-christmas-tree/main/tree.py)。浏览器直接打开了文字，就右键另存为。
3. 打开终端（Windows 叫 PowerShell），进到放文件的文件夹，输入

```sh
python3 tree.py
```

Windows 上写 `python tree.py`。把窗口拉大一点，树会跟着变大。按 Ctrl+C 停。

一步都没做过也没关系。把 `tree.py` 发给你平时用的 AI，跟它说「带我把这个跑起来」。

## 往上挂

跑起来以后直接打字，按回车。也可以一开始就挂好

```sh
python3 tree.py 🐟 小川 你的名字
```

想让挂件自己动，翻到 `tree.py` 最下面，写一个函数

```python
@hang
def heart(t):          # t 是过了几秒
    return "💗" if int(t * 2) % 2 else "🤍"
```

## 能学到什么

想看懂它，按这个顺序读 `tree.py`。

| 找哪里 | 学什么 |
|---|---|
| `ornaments` 和 `hang` | 列表怎么用。整棵树能让人往上挂，靠的就是往列表里加一样东西 |
| `NEEDLES` | 循环和随机数。五千多根松针是一个循环撒出来的 |
| `spiral` 和 `place` | 正弦和余弦。一根线怎么绕着树转，立体的东西怎么画到平面上 |
| `draw` 最后一段 | 一个字符格怎么当两个点用，让终端也能画画 |

改几个数看看会怎样。`SPIN` 改成 3，树会转得飞快。`high * 5` 有两处，里面的 5 都改成 8，树就有八层。

## 为什么做它

1989 年圣诞节，[Python 的作者](https://www.python.org/doc/essays/foreword/)放假在家没什么事，写了 Python 的开头。后来大家不断往上加东西，它才长成今天的样子。这棵树也一样，欢迎拿去改。

代码由 Claude 写，Rex 出的主意。MIT 许可，随便用。
