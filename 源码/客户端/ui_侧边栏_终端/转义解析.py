'把终端输出里的 SGR 折成样式，并把按键收成终端序列'
from __future__ import annotations
import re

__all__=['折SGR','屏幕缓冲','切出未完转义','按键序列','样式键表']

CSI尾=re.compile(r'\x1b\[([\x30-\x3f]*)[\x20-\x2f]*([\x40-\x7e])')#ECMA-48 完整 CSI
清屏序列=re.compile(r'\x1b\[([0-9;]*)J')#ED 擦屏
SGR序列=re.compile(r'\x1b\[([\x30-\x3f]*)m')#SGR 颜色与装饰
命令键表=frozendict({
    'Enter':'\r',
    'Backspace':'\x7f',
    'Tab':'\t',
    'Escape':'\x1b',
    'ArrowUp':'\x1b[A',
    'ArrowDown':'\x1b[B',
    'ArrowRight':'\x1b[C',
    'ArrowLeft':'\x1b[D',
    'Home':'\x1b[H',
    'End':'\x1b[F',
    'Delete':'\x1b[3~',
    'Insert':'\x1b[2~',
    'PageUp':'\x1b[5~',
    'PageDown':'\x1b[6~',
})#浏览器键名到终端序列
控制键表=frozendict({
    'a':'\x01','b':'\x02','c':'\x03','d':'\x04','e':'\x05','f':'\x06','g':'\x07',
    'h':'\x08','i':'\x09','j':'\x0a','k':'\x0b','l':'\x0c','m':'\x0d','n':'\x0e',
    'o':'\x0f','p':'\x10','q':'\x11','r':'\x12','s':'\x13','t':'\x14','u':'\x15',
    'v':'\x16','w':'\x17','x':'\x18','y':'\x19','z':'\x1a','[':'\x1b','\\':'\x1c',
    ']':'\x1d',
})#Ctrl 组合到 C0
样式键表=frozendict({
    'backgroundColor':'background-color',
    'color':'color',
    'fontWeight':'font-weight',
    'fontStyle':'font-style',
    'textDecoration':'text-decoration',
    'opacity':'opacity',
    'visibility':'visibility',
})#解析ansi行的驼峰键到 CSS 属性名
标准前景码={str(号码) for 号码 in list(range(30,38))+list(range(90,98))}#SGR 前景
标准背景码={str(号码) for 号码 in list(range(40,48))+list(range(100,108))}#SGR 背景
关闭属性=frozendict({
    '22':('1','2'),
    '23':('3',),
    '24':('4',),
    '25':('5','6'),
    '27':('7',),
    '28':('8',),
    '29':('9',),
})#SGR 关闭码到被关掉的属性码
默认SGR={'前景':'','背景':'','属性':[]}#无样式


def 折SGR(状态:dict,文本:str)->dict:
    '按文本里的 SGR 推进已开样式。返回新的前景、背景和属性'
    当前={
        '前景':状态['前景'],
        '背景':状态['背景'],
        '属性':list(状态['属性']),
    }
    for 匹配 in SGR序列.finditer(文本):
        参数=匹配.group(1) or ''
        if 参数=='':
            码列表=['0']
        else:
            码列表=参数.split(';')
        索引=0
        while 索引<len(码列表):
            样式码=码列表[索引]
            if 样式码=='' or 样式码=='0':
                当前={'前景':'','背景':'','属性':[]}
                索引+=1
                continue
            if 样式码=='38' or 样式码=='48':
                #2 是真彩色，占 4 个参数；5 是 256 色，占 2 个参数
                if 索引+1<len(码列表):
                    颜色模式=码列表[索引+1]
                else:
                    颜色模式=''
                if 颜色模式=='2':
                    参数跨度=4
                elif 颜色模式=='5':
                    参数跨度=2
                else:
                    参数跨度=0
                颜色值=';'.join(码列表[索引:索引+参数跨度+1])
                if 样式码=='38':
                    当前['前景']=颜色值
                else:
                    当前['背景']=颜色值
                索引+=参数跨度+1
                continue
            if 样式码=='39':
                当前['前景']=''
            elif 样式码=='49':
                当前['背景']=''
            elif 样式码 in 标准前景码:
                当前['前景']=样式码
            elif 样式码 in 标准背景码:
                当前['背景']=样式码
            else:
                关闭=关闭属性.get(样式码)
                if 关闭 is not None:
                    留下=[]
                    for 属性码 in 当前['属性']:
                        if 属性码 not in 关闭:
                            留下.append(属性码)
                    当前['属性']=留下
                elif 样式码 not in 当前['属性']:
                    当前['属性'].append(样式码)
            索引+=1
    return 当前


class 屏幕缓冲:
    '界面侧的行缓冲。快照给全量，输出帧只追加。最终重放交给解析ansi行'
    def __init__(自身):
        '一行空屏，列数与行数等快照盖上来'
        自身.行列表=['']
        自身.列数=80
        自身.行数=24
        自身.回滚=0
        自身.样式=dict(默认SGR)
        自身.未完转义=''

    def 重置(自身,屏幕:dict):
        '换成终端视图交来的全量屏幕'
        自身.行列表=[]
        for 文本 in 屏幕['lines']:
            自身.行列表.extend(文本.split('\n'))
        if len(自身.行列表)==0:#缓冲至少留一行，否则光标没有挂点
            自身.行列表=['']
        自身.列数=屏幕['cols']
        自身.行数=屏幕['rows']
        自身.回滚=屏幕['scrollback']
        自身.样式=dict(默认SGR)#快照每行自带样式，跨行状态从零开始
        自身.未完转义=''
        自身.裁到上限()

    def 追加(自身,数据:str):
        '把输出帧接到最后一行。半截转义留到下一块'
        文本=自身.未完转义+数据
        自身.未完转义=''
        文本,自身.未完转义=切出未完转义(文本)
        if 文本=='':
            return
        最后的清屏=None
        for 匹配 in 清屏序列.finditer(文本):
            if 匹配.group(1) in ('2','3'):#ED 2/3 才是整屏擦掉
                最后的清屏=匹配
        if 最后的清屏 is not None:
            文本=文本[最后的清屏.end():]
            自身.行列表=[]
        段列=文本.split('\n')
        if len(自身.行列表)==0:
            自身.行列表=['']
        for 序号,段文本 in enumerate(段列):
            if 序号>0:
                #新行带上仍开着的样式，逐行渲染时才不会把跨行状态丢掉
                前缀码=list(自身.样式['属性'])
                if 自身.样式['前景']:
                    前缀码.append(自身.样式['前景'])
                if 自身.样式['背景']:
                    前缀码.append(自身.样式['背景'])
                if len(前缀码)==0:
                    前缀=''
                else:
                    前缀='\x1b['+';'.join(前缀码)+'m'
                自身.行列表.append(前缀)
            自身.行列表[-1]+=段文本
            自身.样式=折SGR(自身.样式,段文本)
        自身.裁到上限()

    def 当前行(自身)->list:
        '当前展示的行。返回副本，调用方改列表不影响缓冲'
        return list(自身.行列表)

    def 裁到上限(自身):
        '总行数不超过可见行加回滚行。配置给 0 时仍留一行'
        上限=自身.行数+自身.回滚
        if 上限<1:
            上限=1
        超出=len(自身.行列表)-上限
        if 超出>0:
            del 自身.行列表[:超出]
        if len(自身.行列表)==0:
            自身.行列表=['']


def 切出未完转义(文本:str)->tuple:
    '把末尾不完整的 CSI 或 OSC 留到下一块，避免把半截序列画出来'
    位置=文本.rfind('\x1b')
    if 位置<0:
        return 文本,''
    尾=文本[位置:]
    if len(尾)==1:
        return 文本[:位置],尾
    if 尾[1]=='[':
        if CSI尾.match(尾) is not None:
            return 文本,''
        return 文本[:位置],尾
    if 尾[1]==']':
        if '\x07' in 尾 or '\x1b\\' in 尾:#BEL 或 ST 才是 OSC 结束
            return 文本,''
        return 文本[:位置],尾
    return 文本,''


def 按键序列(事件:object)->str|None:
    '固定键与 Ctrl 组合映射成终端序列。普通可打印键交给输入事件'
    if 事件.isComposing or 事件.keyCode==229:#229 是输入法组合占用的键码
        return None
    键名=事件.key
    if 键名 in 命令键表:
        return 命令键表[键名]
    if 事件.metaKey and not 事件.ctrlKey:#Command 留给页面快捷键
        return None
    if 事件.ctrlKey:
        if 键名=='':
            小写=''
        else:
            小写=键名.lower()
        if 事件.shiftKey and 小写 in ('c','v'):#留给浏览器复制粘贴
            return None
        if 小写 in 控制键表:
            return 控制键表[小写]
    return None
