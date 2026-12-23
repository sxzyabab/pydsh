'''终端视觉令牌。颜色、字形与间距只在这里定义，其余模块只引用语义名'''
from __future__ import annotations
import os
from dataclasses import dataclass as 数据类
from ..异常 import 样式错误

__all__=['色彩','令牌色','属性码','字形','间距','终端字形','终端间距']

@数据类(frozen=True)
class 样式令牌:
    '一条样式令牌：样式名与它在终端上对应的 SGR 片段'
    名:str
    片段:str

@数据类(frozen=True)
class 令牌表:
    '样式名到 SGR 片段的对照，按声明顺序线性查'
    项:tuple

    def 取(自身,名:str)->str|None:
        '按样式名取 SGR 片段；不在表里交回 None'
        for 项 in 自身.项:
            if 项.名==名:
                return 项.片段
        return None

令牌色=令牌表((
    样式令牌('正文','38;5;252'),
    样式令牌('次要','38;5;245'),
    样式令牌('边框','90'),
    样式令牌('强调','38;5;75'),
    样式令牌('成功','38;5;78'),
    样式令牌('警告','38;5;214'),
    样式令牌('错误','38;5;203'),
    样式令牌('代码','38;5;80'),
    样式令牌('行内','38;5;176'),
    样式令牌('用户','38;5;111'),
    样式令牌('助手','38;5;79'),
    样式令牌('目录','38;5;110'),
    样式令牌('分隔','38;5;67'),
))

属性码=令牌表((
    样式令牌('粗体','1'),
    样式令牌('下划线','4'),
    样式令牌('反显','7'),
))

@数据类(frozen=True)
class 终端字形:
    '终端上用的单字符标记：状态点、折叠箭头、滚动条与列表符号'
    成功:str
    失败:str
    进行:str
    等待:str
    展开:str
    折叠:str
    未读:str
    勾选:str
    未勾:str
    回底:str
    流尾:str
    工具组:str
    待办:str
    滚动轨:str
    滚动拇指:str

字形=终端字形(
    成功='✓',
    失败='✗',
    进行='⋯',
    等待='⏸',
    展开='▾',
    折叠='▸',
    未读='●',
    勾选='☑',
    未勾='☐',
    回底='↓',
    流尾='▍',
    工具组='⚙',
    待办='☰',
    滚动轨='▕',
    滚动拇指='█',
)

@数据类(frozen=True)
class 终端间距:
    '布局几何规格：缩进与两栏宽度按终端列，撰写器高度按行'
    缩进:int
    撰写器最小行:int
    撰写器最大行:int
    左栏列:int
    右栏列:int

间距=终端间距(缩进=2,撰写器最小行=3,撰写器最大行=8,左栏列=26,右栏列=38)

@数据类(frozen=True)
class 色彩:
    '一次渲染可用的色彩能力，降级由环境决定'
    有色:bool
    粗体:bool
    反显:bool

    @classmethod
    def 从环境(类)->色彩:
        '按 NO_COLOR、TERM 决定颜色与属性；NO_COLOR 只关颜色不关属性'
        环境=os.environ
        if 环境.get('TERM')=='dumb':
            return 类(False,False,False)
        if 环境.get('NO_COLOR') is not None:
            return 类(False,True,True)
        return 类(True,True,True)

    def 描述(自身)->str:
        '写成一行便于状态栏与帮助显示'
        项=[]
        if 自身.有色:
            项.append('颜色')
        if 自身.粗体:
            项.append('粗体')
        if 自身.反显:
            项.append('反显')
        return ' + '.join(项) if len(项)>0 else '纯文本'

    def 编码(自身,样式:tuple)->str:
        '把样式名元组编成 SGR 起始序列。未知名直接报错，不做静默忽略'
        码=[]
        for 名 in 样式:
            颜色=令牌色.取(名)
            if 颜色 is not None:
                if 自身.有色:
                    码.append(颜色)
                continue
            属性=属性码.取(名)
            if 属性 is not None:
                if 名=='粗体' and not 自身.粗体:
                    continue
                if 名=='反显' and not 自身.反显:
                    continue
                码.append(属性)
                continue
            raise 样式错误(f'未知样式名 {名}')
        if len(码)==0:
            return ''
        return '\x1b['+';'.join(码)+'m'
