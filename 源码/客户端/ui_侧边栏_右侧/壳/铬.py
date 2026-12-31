'条尾的两个按钮和全屏字形'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,span
lazy from pywebbridge.元素.SVG import svg
lazy from ...ui_基础界面组件 import path
lazy from ...ui_基础界面组件 import 具名图标
lazy from ...ui_基础界面组件 import 悬停提示,锚名工具
lazy from ...ui_基础界面组件 import 组件
lazy from .样式_右侧侧栏 import 样式模块,所有样式

__all__=[
    '面板铬','铬规格','读铬规格','全屏字形','退出全屏字形',
    '样式模块','所有样式',
]


全屏路径='M2.33203 10.4054V13.1681C2.33229 13.444 2.55605 13.6681 2.83203 13.6681H5.49512V14.6681H2.83203C2.00376 14.6681 1.33229 13.9963 1.33203 13.1681V10.4054H2.33203ZM14.6689 13.1681C14.6687 13.996 13.9968 14.6676 13.1689 14.6681H10.4951V13.6681H13.1689C13.4445 13.6676 13.6687 13.4437 13.6689 13.1681V10.4054H14.6689V13.1681ZM13.1689 1.33118C13.9969 1.33163 14.6688 2.00315 14.6689 2.83118V5.4054H13.6689V2.83118C13.6688 2.55544 13.4446 2.33162 13.1689 2.33118H10.4951V1.33118H13.1689ZM5.49512 2.33118H2.83203C2.55598 2.33118 2.33218 2.55516 2.33203 2.83118V5.4054H1.33203V2.83118C1.33218 2.00288 2.00369 1.33118 2.83203 1.33118H5.49512V2.33118Z'


class 全屏字形(svg):
    '扩到视口的四个角'

    def __init__(自身):
        '纯静态字形，属性与路径都写在描述里'
        super().__init__({
            'width':'16','height':'16','viewBox':'0 0 16 16','fill':'none','aria-hidden':'true',
        },path({'d':全屏路径,'fill':'currentColor'}))


class 退出全屏字形(svg):
    '从全屏收回的两角'

    def __init__(自身):
        '纯静态字形，属性与路径都写在描述里'
        super().__init__({
            'width':'16','height':'16','viewBox':'0 0 16 16','fill':'none','aria-hidden':'true',
        },
            path({'d':'M9 2.5V6C9 6.26522 9.10536 6.51957 9.29289 6.70711C9.48043 6.89464 9.73478 7 10 7H13.5','stroke':'currentColor'}),
            path({'d':'M7 13.5V10C7 9.73478 6.89464 9.48043 6.70711 9.29289C6.51957 9.10536 6.26522 9 6 9H2.5','stroke':'currentColor'}),
        )


@数据类(frozen=True)
class 铬规格:
    '条尾两个按钮这一轮的文案与状态。缺省语义见 读铬规格'
    会话标识:object=None
    全屏:bool=False
    存储:object=None
    切换全屏:object=None
    模式文:str='全屏'
    下一:str='fullscreen'
    模式无障碍:str|None=None
    模式提示:str='全屏'
    切换无障碍:str|None=None
    收起提示:str='收起侧边栏'


def 读快捷键(快捷表:list|tuple,标识:str)->tuple:
    '目录里这一条。缺席时是空键表与没有无障碍串'
    for 行 in 快捷表:
        if type(行) is not dict or 行.get('id')!=标识:
            continue
        键=()
        if type(行.get('keys')) in (list,tuple):
            键=tuple(str(项) for 项 in 行['keys'])
        无障碍=None
        if 行.get('aria') is not None:
            无障碍=str(行['aria'])
        return 键,无障碍
    return (),None


def 读铬规格(属性:object)->铬规格:
    '外部协议只在这里读一次。键帽从快捷键目录接在文案后面。'
    #不可调用的切换、不是列表的目录，都当成没有
    if type(属性) is not dict:
        raise TypeError('面板铬份额必须是 dict')
    会话标识=属性.get('会话标识')
    全屏=属性.get('全屏') is True
    存储=属性.get('存储')
    切换全屏=属性.get('切换全屏')
    if not callable(切换全屏):
        切换全屏=None
    快捷表=属性.get('快捷键')
    if type(快捷表) not in (list,tuple):
        快捷表=()
    #模式钮和收起钮各取自己的快捷键
    模式键,模式无障碍=读快捷键(快捷表,'pane.fullscreen.toggle')
    切换键,切换无障碍=读快捷键(快捷表,'sidebar.right.toggle')
    #全屏时下一态是 push，否则是 fullscreen
    if 全屏:
        模式文='退出全屏'
        下一='push'
    else:
        模式文='全屏'
        下一='fullscreen'
    模式提示=模式文
    if len(模式键)>0:
        模式提示=模式文+' '+' '.join(模式键)
    收起提示='收起侧边栏'
    if len(切换键)>0:
        收起提示=收起提示+' '+' '.join(切换键)
    return 铬规格(
        会话标识=会话标识,全屏=全屏,存储=存储,切换全屏=切换全屏,
        模式文=模式文,下一=下一,模式无障碍=模式无障碍,模式提示=模式提示,
        切换无障碍=切换无障碍,收起提示=收起提示,
    )


class 面板铬(组件):
    '条尾的全屏和收起'
    __样式表__=所有样式
    必需份额=('存储',)

    def __init__(自身,属性:dict):
        '只记份额与两个锚名'
        super().__init__(属性)
        #锚名一次算定：按钮与气泡必须写同一个字符串
        自身.模式锚名=锚名工具.新锚名('铬模式')
        自身.收起锚名=锚名工具.新锚名('铬收起')
        自身.悬停键=None#停在哪个按钮上

    def 悬停(自身,悬停键名:str|None):
        '指针进来或出去。只有键变了才刷新'
        if 自身.悬停键==悬停键名:
            return
        自身.悬停键=悬停键名
        自身.刷新()

    def 子组件(自身)->tuple:
        '两颗按钮各带一条说明'
        规格=读铬规格(自身.属性)
        return (
            ('模式提示',悬停提示,{
                '锚名':自身.模式锚名,
                '标签':规格.模式提示,
                '方位':'bottom',
                '打开':自身.悬停键=='模式',
            }),
            ('收起提示',悬停提示,{
                '锚名':自身.收起锚名,
                '标签':规格.收起提示,
                '方位':'bottom',
                '打开':自身.悬停键=='收起',
            }),
        )

    def 收起图(自身)->object:
        '收起按钮的字形。模块样式写在描述上'
        图=具名图标.左栏16({'class':'collapseGlyph'})
        图.属性['data-dsh-css']=样式模块
        return 图

    def 换全屏字形(自身,规格:铬规格)->object:
        '全屏时交出收回字形'
        if 规格.全屏:
            return 退出全屏字形()
        return 全屏字形()

    def 渲染(自身)->object:
        '两个按钮与它们的说明。字形与状态每轮重算'
        规格=读铬规格(自身.属性)
        return span({'style':'display:contents'},
            button({
                'type':'button',
                'class':'iconButton',
                'data-dsh-css':样式模块,
                'aria-label':规格.模式文,
                'aria-keyshortcuts':规格.模式无障碍,
                'data-sidebar-right-mode':规格.下一,
                '被点击时':自身.切模式,
                '指针进入时':自身.进入模式,
                '指针离开时':自身.离开,
            },自身.换全屏字形(规格),样式={'anchor-name':自身.模式锚名}),
            button({
                'type':'button',
                'class':'iconButton',
                'data-dsh-css':样式模块,
                'aria-keyshortcuts':规格.切换无障碍,
                'data-sidebar-right-toggle':'',
                '被点击时':自身.收起,
                '指针进入时':自身.进入收起,
                '指针离开时':自身.离开,
            },自身.收起图(),样式={'anchor-name':自身.收起锚名}),
            自身.取坑('模式提示'),
            自身.取坑('收起提示'),
        )

    def 进入模式(自身,事件:object=None):
        '指针停在全屏钮上'
        自身.悬停('模式')

    def 进入收起(自身,事件:object=None):
        '指针停在收起钮上'
        自身.悬停('收起')

    def 离开(自身,事件:object=None):
        '指针离开按钮'
        自身.悬停(None)

    def 切模式(自身,_事件:object=None):
        '全屏或退出'
        切换=读铬规格(自身.属性).切换全屏
        if 切换 is not None:
            切换()

    def 收起(自身,_事件:object=None):
        '展开和收起对调'
        规格=读铬规格(自身.属性)
        存储=规格.存储
        if 存储 is not None:
            存储.切换展开(规格.会话标识)
