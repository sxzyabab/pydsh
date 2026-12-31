'行内物理键录制，并按用户核对过的修订保存'
from __future__ import annotations
lazy import re
lazy from dataclasses import dataclass as 数据类
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,span
lazy from ..ui_基础界面组件 import 快捷键组
lazy from ..ui_基础界面组件 import 组件
lazy from .反馈 import 快捷键失败,快捷键读取失败,套用
lazy from .样式_参考 import 样式模块,所有样式 as 参考样式表

__all__=['快捷键编辑器','快捷键编辑器规格','读快捷键编辑器规格','样式模块','所有样式']

所有样式=参考样式表
快捷键状态变了='shortcuts/changed'#快捷键注册表重算完广播
修饰码=re.compile(r'^(Control|Alt|Shift|Meta)(Left|Right)$')
元键=re.compile(r'^Meta(Left|Right)$')
左右后缀=re.compile(r'(Left|Right)$')
修饰键顺序=('control','alt','shift','meta')


@数据类(frozen=True)
class 编辑器规格:
    '''行内录键器这一轮要读的命令与回调。
    target 必须有 id 与 label；binding 缺席时是 None。
    platform、runtime 决定和弦录法与帮助文。
    onClose、onSaved、onError 缺席时不通知业主。
    '''
    目标标识:str
    目标标签:str
    目标绑定:object
    平台:str
    运行时:str
    编辑:可调用
    录制:可调用
    描述绑定:可调用
    快捷键:object
    关闭:可调用|None=None
    已保存:可调用|None=None
    出错:可调用|None=None


def 读命令行(目标:object)->tuple:
    'target 只在这里读一次'
    if type(目标) is not dict:
        raise TypeError('编辑器的 target 必须是 dict')
    绑定=目标.get('binding')
    return str(目标['id']),str(目标['label']),绑定


def 读编辑器规格(属性:object)->编辑器规格:
    '份额只在这里读一次。目标与四个回调缺席时抛 KeyError'
    if type(属性) is not dict:
        raise TypeError('快捷键编辑器份额必须是 dict')
    标识,标签,绑定=读命令行(属性['target'])
    关闭=属性.get('onClose')
    已保存=属性.get('onSaved')
    出错=属性.get('onError')
    return 编辑器规格(
        目标标识=标识,
        目标标签=标签,
        目标绑定=绑定,
        平台=属性['platform'],
        运行时=属性['runtime'],
        编辑=属性['edit'],
        录制=属性['recording'],
        描述绑定=属性['describeBinding'],
        快捷键=属性['快捷键'],
        关闭=关闭,
        已保存=已保存,
        出错=出错,
    )


def 读配置字段(配置:object)->tuple:
    '配置快照的状态与修订'
    if type(配置) is not dict:
        raise TypeError('快捷键配置快照必须是 dict')
    状态=配置.get('status')
    状态='' if 状态 is None else 状态
    修订=配置.get('revision')
    return 状态,修订


class 快捷键编辑器(组件):
    '对着用户核对过的配置保存松开的物理组合。失败留下草稿，可以再录'
    __样式表__=参考样式表
    __监听事件__=(快捷键状态变了,)

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '记下命令和录键态'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        规格=读编辑器规格(合并)
        配置=规格.快捷键.读配置()
        _,修订=读配置字段(配置)
        自身.修订=修订
        自身.候选=None
        自身.已捕获=False
        自身.忙=False
        自身.原生就绪=规格.运行时=='web'
        自身.消息=''
        自身.重试=None
        自身.写入中=False
        自身.按住=set()
        自身.待定=None
        自身.已死=False
        自身.已拦=False
        自身.已启用=False

    def 渲染(自身)->object:
        '恢复、录键、说明与过期重试。根是一行行内编辑器'
        规格=读编辑器规格(自身.属性)
        #忙、过期或配置没就绪时，恢复和移除都不可按
        自身.启用录制(规格)
        配置=规格.快捷键.读配置()
        配置状态,_=读配置字段(配置)
        只读=自身.忙 or 自身.过期() or 配置状态!='ready'
        控件子=[button({
            'type':'button',
            'class':'inlineAction',
            'data-dsh-css':样式模块,
            '被点击时':自身.点击_恢复按钮,
            'disabled':只读,
        },'恢复默认')]
        if 规格.目标绑定 is not None:
            控件子.append(button({
                'type':'button',
                'class':'inlineAction',
                'data-dsh-css':样式模块,
                '被点击时':自身.点击_清除按钮,
                'disabled':只读,
            },'移除'))
        控件子.append(自身.计算录钮(规格))
        子=[div({'class':'inlineControls','data-dsh-css':样式模块},*控件子),
            span({'class':'srOnly','data-dsh-css':样式模块},自身.帮助文(规格))]
        if 自身.过期():
            子.append(div({'class':'review','data-dsh-css':样式模块},
                span({'data-dsh-css':样式模块},
                    '快捷键配置或可用命令已更新。请核对最新键位后再保存。'),
                button({
                    'type':'button',
                    'class':'inlineAction',
                    'data-dsh-css':样式模块,
                    '被点击时':自身.点击_核对按钮,
                    'disabled':自身.忙,
                },'已核对最新配置')))
        if 自身.重试 is not None and not 自身.过期():
            子.append(button({
                'type':'button',
                'class':'inlineAction',
                'data-dsh-css':样式模块,
                '被点击时':自身.点击_重试按钮,
                'disabled':只读,
            },'重试保存'))
        return div({
            'class':'inlineEditor',
            'data-dsh-css':样式模块,
            'role':'group',
            'aria-label':规格.目标标签,
            'aria-busy':'true' if 自身.忙 else 'false',
        },*子)

    def 计算录钮(自身,规格:编辑器规格)->object:
        '录键钮。已捕获且没有消息时显示录到的键'
        类名='recorder'
        if 自身.消息!='':
            类名=类名+' invalid'
        属性={
            'class':类名,
            'data-dsh-css':样式模块,
            'data-录制钮':'',
            'type':'button',
            'aria-label':'按下快捷键',
            '失焦时':自身.录钮失焦,
            '被点击时':自身.点击_录制按钮,
        }
        if not 自身.原生就绪:
            属性['disabled']=True
        if 自身.忙 or not 自身.原生就绪:
            属性['aria-disabled']='true'
        if 自身.消息!='':
            属性['aria-invalid']='true'
        if 自身.已捕获 and 自身.消息=='' and 自身.候选 is not None:
            键列=规格.描述绑定(自身.候选)['keys']
            return button(属性,span({
                'class':'recorded',
                'data-dsh-css':样式模块,
            },快捷键组(键列),样式={
                'display':'inline-flex','align-items':'center'}))
        return button(属性,'按下快捷键')

    def 启用录制(自身,规格:编辑器规格):
        '打开录键保护。宿主没有原生支持时把说明留在这一轮的文案里'
        if 自身.已启用:
            return
        自身.已启用=True
        try:
            规格.录制(True)
            自身.原生就绪=True
        except Exception:
            自身.原生就绪=False
            自身.消息='无法启用桌面录键保护，请关闭后重试。'

    def 桌面和弦(自身)->bool:
        '桌面 macOS 和 Windows 用和弦录制'
        规格=读编辑器规格(自身.属性)
        return 规格.运行时=='desktop' and (规格.平台=='macos' or 规格.平台=='windows')

    def 过期(自身)->bool:
        '草稿修订落后于当前配置'
        规格=读编辑器规格(自身.属性)
        配置=规格.快捷键.读配置()
        _,修订=读配置字段(配置)
        return 自身.修订!=修订

    def 报告(自身,规格:编辑器规格,文本:str):
        '写下失败句并交给速查吐司'
        自身.消息=文本
        if 规格.出错 is not None:
            规格.出错(文本)
        自身.刷新()

    def 重置缓冲(自身):
        '清掉还没松开的和弦，不改已经显示的候选'
        自身.待定=None
        自身.按住.clear()
        自身.已拦=False
        自身.已死=False

    def 保存(自身,规格:编辑器规格,操作:dict,已核修订:object=None):
        '串行写入。保存成功就交给关闭，失败留下可重试的草稿'
        if 自身.写入中:
            return
        if 已核修订 is None:
            已核修订=自身.修订
        自身.写入中=True
        自身.忙=True
        自身.刷新()
        结果=规格.编辑(操作,已核修订)
        自身.写入中=False
        自身.忙=False
        if 结果['status']=='saved':
            if 规格.已保存 is not None:
                规格.已保存()
            return
        if 操作['type']=='set':
            自身.重试=操作['binding']
        else:
            自身.重试=None
        目录=list(规格.快捷键.读目录())
        固定=list(规格.快捷键.读固定目录())
        自身.报告(规格,快捷键失败(结果,目录+固定,规格.运行时))

    def 捕获(自身,规格:编辑器规格,绑定:object,标识:str):
        '校验冲突和修订后再保存'
        自身.候选=绑定
        自身.已捕获=True
        自身.重试=None
        描述=规格.描述绑定(绑定)
        目录=list(规格.快捷键.读目录())
        固定=list(规格.快捷键.读固定目录())
        全部=目录+固定
        冲突名=[]
        for 值 in 描述['conflicts']:
            if 值==标识:
                continue
            名=值
            for 行 in 全部:
                if 行['id']==值:
                    名=行['label']
                    break
            冲突名.append(名)
        #绑定本身不合法时先报。和别的命令撞了就点名占用者，先不写
        if 描述['issue'] is not None:
            自身.报告(规格,套用(描述['issue']))
            return
        if len(冲突名)>0:
            自身.报告(规格,'已被「'+', '.join(冲突名)+'」占用')
            return
        if 自身.过期():
            自身.重试=绑定
            自身.报告(规格,'快捷键配置或可用命令已更新。请核对最新键位后再保存。')
            return
        配置=规格.快捷键.读配置()
        配置状态,_=读配置字段(配置)
        if 配置状态!='ready':
            if 配置状态=='loading':
                自身.报告(规格,'快捷键尚未准备好，请稍后重试。')
            else:
                自身.报告(规格,快捷键读取失败(配置,规格.运行时))
            return
        自身.保存(规格,{'type':'set','id':标识,'binding':绑定})

    def 按下(自身,事件:object):
        '捕获阶段记录物理键。Esc 退出，修饰键只更新和弦'
        if 自身.已死 is True:
            return
        规格=读编辑器规格(自身.属性)
        桌面=自身.桌面和弦()
        合成中=事件.isComposing == True
        if 合成中 or 事件.getModifierState('AltGraph'):
            if 桌面:
                自身.重置缓冲()
            return
        在录钮=事件.target.getAttribute('data-录制钮') != None
        无修饰=(
            not 事件.ctrlKey and not 事件.altKey
            and not 事件.metaKey and not 事件.shiftKey
        )
        if (not 桌面 or not 在录钮) and 事件.key=='Escape' and 无修饰:
            事件.preventDefault()
            事件.stopPropagation()
            if not 事件.repeat and not 自身.写入中:
                if 规格.关闭 is not None:
                    规格.关闭()
            return
        平台=规格.平台
        #网页上 macOS 的录制钮把 Option 加 Command 加 N 留给浏览器
        命令死键=(
            规格.运行时=='web' and 平台=='macos' and 在录钮
            and 事件.code=='KeyN' and 事件.metaKey and 事件.altKey
            and not 事件.ctrlKey and not 事件.shiftKey
        )
        if 事件.key=='Dead' and not 命令死键:
            if 桌面:
                自身.重置缓冲()
            自身.已死=True
            return
        if 自身.已死:
            自身.已死=False
            return
        对照={
            'control':事件.ctrlKey,
            'alt':事件.altKey,
            'shift':事件.shiftKey,
            'meta':事件.metaKey,
        }
        修饰=[]
        for 名 in 修饰键顺序:
            if 对照[名]:
                修饰.append(名)
        录制制表=桌面 or ((平台=='macos' or 平台=='windows') and len(修饰)>=3)
        if not 在录钮 or (事件.key=='Tab' and not 录制制表):
            return
        事件.preventDefault()
        事件.stopPropagation()
        if 自身.写入中 or 事件.repeat:
            return
        if 修饰码.match(事件.code):
            if 桌面 and 自身.待定 is not None:
                自身.重置缓冲()
                自身.候选=None
                自身.已捕获=False
                自身.刷新()
            return
        if 桌面:
            自身.按住.add(事件.code)
            if 自身.已拦:
                return
            if len(自身.按住)>2:
                自身.已拦=True
                自身.待定=None
                自身.报告(规格,'最多同时按下两个非修饰键。请松开后重试。')
                return
        try:
            其余=[]
            if 桌面:
                for 码 in 自身.按住:
                    if 码!=事件.code:
                        其余.append(码)
            候选={'code':事件.code,'modifiers':修饰}
            if len(其余)>0:
                候选['secondCode']=其余[0]
            自身.待定=规格.描述绑定(候选)['binding']
            自身.候选=自身.待定
            自身.已捕获=桌面
            自身.消息=''
            自身.重试=None
            自身.刷新()
        except Exception:
            自身.已拦=桌面
            自身.待定=None
            自身.报告(规格,'暂不支持这个按键。')

    def 抬起(自身,事件:object):
        '松开时提交已经录到的组合'
        if 自身.已死 is True:
            return
        规格=读编辑器规格(自身.属性)
        自身.按住.discard(事件.code)
        桌面=自身.桌面和弦()
        在录钮=事件.target.getAttribute('data-录制钮') != None
        if 桌面 and 在录钮:
            事件.preventDefault()
            事件.stopPropagation()
        待定=自身.待定
        是这条=False
        if 待定 is not None:
            if 待定['code']==事件.code:
                是这条=True
            elif 待定.get('secondCode')==事件.code:
                是这条=True
            else:
                码名=左右后缀.sub('',事件.code).lower()
                for 修饰名 in 待定['modifiers']:
                    if 修饰名==码名:
                        是这条=True
        绑定=待定 if 是这条 else None
        if 绑定 is not None:
            自身.待定=None
            自身.已拦=桌面
        平台=规格.平台
        #macOS 松开 Command 时清掉还按着的修饰，避免下一组粘住
        if 桌面 and (
            len(自身.按住)==0
            or (平台=='macos' and 元键.match(事件.code) is not None)
        ):
            自身.按住.clear()
            自身.已拦=False
        if 绑定 is None:
            return
        自身.捕获(规格,绑定,规格.目标标识)

    def 页面失焦(自身,事件:object=None):
        '窗口或合成开始时清掉桌面和弦。录键过程中的失焦不算'
        if 自身.已死:
            return
        自身.重置缓冲()
        if 自身.桌面和弦():
            自身.候选=None
            自身.已捕获=False
            自身.刷新()

    def 焦点进入(自身,事件:object):
        '焦点离开录键钮时，桌面和弦作废'
        在录钮=事件.target.getAttribute('data-录制钮') != None
        if not 在录钮:
            自身.页面失焦()

    def 录钮失焦(自身,事件:object):
        '失去录键钮焦点时清掉和弦'
        if 事件.target.getAttribute('data-录制钮') == None:
            return
        自身.重置缓冲()

    def 点击_恢复按钮(自身,事件:object=None):
        '把这条命令恢复成默认'
        规格=读编辑器规格(自身.属性)
        自身.保存(规格,{'type':'reset','id':规格.目标标识})

    def 点击_清除按钮(自身,事件:object=None):
        '去掉这条命令的快捷键'
        规格=读编辑器规格(自身.属性)
        自身.保存(规格,{
            'type':'set','id':规格.目标标识,'binding':None,
        })

    def 点击_核对按钮(自身,事件:object=None):
        '接受当前配置修订，清掉过期提示'
        规格=读编辑器规格(自身.属性)
        配置=规格.快捷键.读配置()
        _,修订=读配置字段(配置)
        自身.修订=修订
        自身.消息=''
        自身.刷新()

    def 点击_重试按钮(自身,事件:object=None):
        '用上次没写成的组合再试一次'
        if 自身.重试 is None:
            return
        规格=读编辑器规格(自身.属性)
        自身.捕获(规格,自身.重试,规格.目标标识)

    def 点击_录制按钮(自身,事件:object=None):
        '清空缓冲，准备再录'
        if 自身.写入中:
            return
        自身.重置缓冲()
        自身.已捕获=False
        自身.消息=''
        自身.重试=None
        自身.刷新()

    def 帮助文(自身,规格:编辑器规格)->str:
        '没有错误时，按平台给出录键说明'
        if 自身.消息!='':
            return 自身.消息
        if 自身.桌面和弦():
            return ''
        运行时=规格.运行时
        平台=规格.平台
        if 运行时!='web':
            return '松开组合键即保存。Tab 切换操作，Esc 退出录键。'
        if 平台=='windows':
            return '可设置 Ctrl+/、Ctrl+,、Ctrl+Alt+按键或 Ctrl+Shift+按键。也支持三个或四个不同修饰键的组合。浏览器或系统占用的组合可能无法送达页面。'
        if 平台=='macos':
            return '可设置 Command+/、Command+,、Command+反斜杠、Control+反引号、Command+Option+按键或 Command+Shift+按键。也支持三个或四个不同修饰键的组合。浏览器或系统占用的组合可能无法送达页面。'
        return '浏览器可用组合：Mod+/、Mod+Shift+,、Mod+Shift+.。Mod 在 Mac 上为 Command，其他系统为 Ctrl。'

    def 拆除(自身):
        '关掉录键保护，再交给外壳摘根'
        if 自身.已启用:
            自身.已启用=False
            规格=读编辑器规格(自身.属性)
            try:
                规格.录制(False)
            except Exception:
                pass#所属窗口可能已经关掉
        super().拆除()
