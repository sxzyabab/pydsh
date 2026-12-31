'用 div 与 span 画有界屏幕。整棵描述每轮重算，滚动位置归零是已认的代价'
from __future__ import annotations
lazy from pywebbridge.元素 import div,span,textarea#屏幕、片段、隐藏输入
lazy from ..ui_基础界面组件 import ansi解析器#一行切成带样式的片段
lazy from .转义解析 import 屏幕缓冲,样式键表,命令键表,控制键表#行缓冲、键表、样式键
lazy from .样式_终端体 import 样式模块,所有样式

__all__=['终端屏幕','所有样式','样式模块']


class 终端屏幕:
    '守住行缓冲与隐藏输入框的描述。键盘回调写进描述，节点每轮随父级重建'
    def __init__(自身):
        '只建缓冲。不建节点，也不听键盘'
        自身.缓冲=屏幕缓冲()
        自身.模型=None
        自身.上次修订=0

    def 同步(自身,状态:dict,模型:object):
        '换模型并吃这一帧。画失败也要确认，否则输出线程永远等'
        自身.换上模型(模型)
        try:
            自身.铺这一帧(状态)
        finally:
            自身.确认这一帧(状态,模型)

    def 换上模型(自身,模型:object):
        '换成另一路终端时丢掉旧缓冲'
        if 自身.模型 is 模型:
            return
        自身.模型=模型
        自身.缓冲=屏幕缓冲()
        自身.上次修订=0

    def 铺这一帧(自身,状态:dict):
        '修订往前走才吃。快照换整屏，输出只追加'
        if 'render' not in 状态:
            return
        渲染=状态['render']
        if 渲染['revision']<=自身.上次修订:
            return
        自身.上次修订=渲染['revision']
        帧=渲染['frame']
        if 帧['type']=='snapshot':
            自身.缓冲.重置(帧['screen'])
        elif 帧['type']=='output':
            自身.缓冲.追加(帧['data'])

    def 确认这一帧(自身,状态:dict,模型:object):
        '这一帧交给模型确认后，它才放下一帧'
        if 'render' not in 状态:
            return
        模型.确认(状态['render']['revision'])

    def 卸下(自身):
        '放掉模型与缓冲'
        自身.模型=None
        自身.缓冲=屏幕缓冲()

    def 计算行描述(自身,文本:str,带光标:bool)->object:
        '一行按解析ansi行切成 span。带光标时把光标块放进这一行末尾'
        段列=ansi解析器.解析行(文本)[0]
        子=[]
        for 片段 in 段列:
            原始样式=片段['style']
            if 原始样式 is None:
                段样式=None
            else:
                段样式={}
                for 键名,样式值 in 原始样式.items():
                    if 键名 in 样式键表:
                        段样式[样式键表[键名]]=样式值
                    else:
                        段样式[键名]=样式值
            子.append(span({},片段['text'],样式=段样式))
        if 带光标:
            子.append(span({
                'class':'cursor',
                'data-dsh-css':样式模块,
                'aria-hidden':'true',
            }))
        return div({'class':'line','data-dsh-css':样式模块},*子)

    def 计算描述(自身,状态:dict,可见:bool,标签:str)->object:
        '屏幕、行盒与隐藏输入框。键盘监听写在属性里，滚动位置不在这里恢复'
        可写=状态['writable']
        行列表=自身.缓冲.当前行()
        末位=len(行列表)-1
        行描述=[]
        for 索引,文本 in enumerate(行列表):
            行描述.append(自身.计算行描述(文本,可写 and 索引==末位))
        #读不到页面计算样式，光标跟着当前字色走
        样式={
            '--terminal-cursor':'currentColor',
            '--terminal-cursor-accent':'transparent',
        }
        return div({
            'class':'screen',
            'data-dsh-css':样式模块,
            'data-terminal-screen':'',#区域判定只认这个空标记，不再认外部库的类名
            'tabIndex':'0',
            'aria-label':标签,
            'aria-hidden':'true' if 可见 is not True else None,
        },
            div({'class':'viewport','data-dsh-css':样式模块},
                div({'class':'lines','data-dsh-css':样式模块},*行描述),
            ),
            textarea({
                'class':'input',
                'data-dsh-css':样式模块,
                'aria-label':'终端输入',
                'autocomplete':'off',
                'autocapitalize':'off',
                'spellcheck':'false',
                'tabIndex':'0',
                'disabled':not 可写,
                '键按下时':自身.按下按键,
                '输入中时':自身.收下输入,
            }),
            样式=样式,
        )

    def 按下按键(自身,事件:object):
        '固定键和 Ctrl 组合直接发序列，可打印键留给输入事件'
        if 事件.isComposing or 事件.keyCode==229:#229 是输入法组合占用的键码
            序列=None
        else:
            键名=事件.key
            if 键名 in 命令键表:
                序列=命令键表[键名]
            elif 事件.metaKey and not 事件.ctrlKey:#Command 留给页面快捷键
                序列=None
            elif 事件.ctrlKey:
                if 键名=='':
                    小写=''
                else:
                    小写=键名.lower()
                if 事件.shiftKey and 小写 in ('c','v'):#留给浏览器复制粘贴
                    序列=None
                elif 小写 in 控制键表:
                    序列=控制键表[小写]
                else:
                    序列=None
            else:
                序列=None
        if 序列 is None:
            return
        事件.preventDefault()
        自身.发送(序列)

    def 收下输入(自身,事件:object):
        '输入框里的文字一次发出后清空'
        框=事件.currentTarget
        文本=框.value
        框.value=''
        if 文本!='':
            自身.发送(文本)

    def 发送(自身,文本:str):
        '输入只在本路可写时交给模型'
        if 自身.模型 is None:
            return
        自身.模型.写入(文本)
