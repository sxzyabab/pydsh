'''按键序列解析。输入是原始字符串，输出是一次按键，剩余留在缓冲里'''
from __future__ import annotations
from dataclasses import dataclass as 数据类

__all__=['按键','按键序列']

@数据类(frozen=True)
class 按键:
    '一次按键。鼠标事件填鼠标字段，其余用种类与字符'
    种类:str
    字符:str=''
    修饰:tuple=()
    鼠标键:int=0
    鼠标行:int=0
    鼠标列:int=0
    鼠标按下:bool=False
    鼠标移动:bool=False

方向号={'A':'上','B':'下','C':'右','D':'左','H':'home','F':'end'}

波浪号={'1':'home','2':'插入','3':'删除','4':'end','5':'上翻页','6':'下翻页'}

控制表={
    '\x01':('控制','a'),'\x02':('控制','b'),'\x03':('控制','c'),'\x04':('控制','d'),
    '\x05':('控制','e'),'\x07':('控制','g'),'\x0b':('控制','k'),
    '\x0e':('控制','n'),'\x0f':('控制','o'),'\x10':('控制','p'),
    '\x11':('控制','q'),'\x12':('控制','r'),'\x15':('控制','u'),'\x17':('控制','w'),
    '\x18':('控制','x'),'\x09':('tab',''),
}

终止符=('A','B','C','D','H','F','~','M','m')

class 按键序列:
    '一串原始字符的按键解析：取出第一个按键，剩余留在缓冲里'
    @staticmethod
    def 取首键(缓冲:str,收尾:bool=False)->tuple:
        '''解析缓冲里的第一个按键，交回 (按键,剩余缓冲)。
        序列不完整且未到收尾时交回 (None,原缓冲)，调用方等下一批字节。'''
        # 空缓冲没有按键
        if 缓冲=='':
            return None,''
        # 括号粘贴的起止
        if 缓冲.startswith('\x1b[200~'):
            return 按键('粘贴开始'),缓冲[6:]
        if 缓冲.startswith('\x1b[201~'):
            return 按键('粘贴结束'),缓冲[6:]
        # F1 有 SS3 和 CSI 两种写法
        if 缓冲.startswith(('\x1bOP','\x1b[11~')):
            return 按键('F1'),缓冲[3:] if 缓冲.startswith('\x1bOP') else 缓冲[5:]
        # 应用光标模式的 SS3 方向键：ESC O A/B/C/D/H/F
        if 缓冲.startswith('\x1bO'):
            if len(缓冲)<3:
                if 收尾:
                    return 按键('未知'),''
                return None,缓冲
            方向=方向号.get(缓冲[2])
            if 方向 is not None:
                return 按键(方向),缓冲[3:]
            return 按键('未知'),缓冲[3:]
        # CSI 按终止符分鼠标、方向键和功能键
        if 缓冲.startswith('\x1b['):
            末尾=按键序列._序列末尾(缓冲)
            if 末尾<0:
                if 收尾:
                    return 按键('未知'),''
                return None,缓冲
            鼠标=按键序列._鼠标(缓冲,末尾)
            if 鼠标 is not None:
                return 鼠标
            键号,修饰=按键序列._解析修饰(缓冲[2:末尾])
            终止=缓冲[末尾]
            if 终止 in 方向号 and 键号 in ('','1'):
                return 按键(方向号[终止],修饰=修饰),缓冲[末尾+1:]
            if 终止=='~' and 键号 in 波浪号:
                return 按键(波浪号[键号],修饰=修饰),缓冲[末尾+1:]
            if 终止=='Z':
                return 按键('反tab'),缓冲[末尾+1:]
            return 按键('未知'),缓冲[末尾+1:]
        # 单独 Esc，或 Alt 加一个字符
        if 缓冲.startswith('\x1b'):
            if len(缓冲)==1:
                return (按键('esc'),'') if 收尾 else (None,缓冲)
            return 按键('字符',字符=缓冲[1],修饰=('alt',)),缓冲[2:]
        # 回车、退格、控制字符，其余当普通字符
        if 缓冲.startswith('\r'):
            return 按键('回车'),缓冲[1:]
        if 缓冲.startswith('\n'):
            return 按键('控制',字符='j'),缓冲[1:]
        if 缓冲.startswith('\x7f') or 缓冲.startswith('\x08'):
            return 按键('退格'),缓冲[1:]
        if 缓冲[0] in 控制表:
            种类,字符=控制表[缓冲[0]]
            return 按键(种类,字符=字符),缓冲[1:]
        return 按键('字符',字符=缓冲[0]),缓冲[1:]

    @staticmethod
    def _序列末尾(缓冲:str)->int:
        '找 CSI 序列的终止位置，找不到交回 -1'
        for 序号 in range(2,len(缓冲)):
            if 缓冲[序号] in 终止符:
                return 序号
        return -1

    @staticmethod
    def _解析修饰(字段串:str)->tuple:
        '把 "1;2" 或 "5;5" 解析成 (键号,修饰元组)'
        段=字段串.split(';')
        键号=段[0]
        修饰=[]
        if len(段)>1:
            位=int(段[1])-1
            if 位&1:
                修饰.append('shift')
            if 位&2:
                修饰.append('alt')
            if 位&4:
                修饰.append('ctrl')
        return 键号,tuple(修饰)

    @staticmethod
    def _鼠标(缓冲:str,末尾:int)->tuple|None:
        '解析 SGR 鼠标序列；不是鼠标就交回 None'
        if not 缓冲.startswith('\x1b[<'):
            return None
        项=缓冲[3:末尾].split(';')
        if len(项)!=3:
            return 按键('未知'),缓冲[末尾+1:]
        码=int(项[0])
        列=int(项[1])
        行=int(项[2])
        按下=缓冲[末尾]=='M'
        键=码&3
        if 码&64:
            return 按键('滚轮',字符=('上' if 键==0 else '下'),鼠标行=行,鼠标列=列),缓冲[末尾+1:]
        return 按键('鼠标',鼠标键=键,鼠标行=行,鼠标列=列,
            鼠标按下=按下,鼠标移动=(码&32)!=0),缓冲[末尾+1:]
