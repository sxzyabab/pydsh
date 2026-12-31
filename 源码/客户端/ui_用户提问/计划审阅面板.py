'计划待审卡片。正文留在侧栏，这里只做决定'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import div,h3,p,section,text
lazy from ..ui_基础界面组件 import 具名图标#要求修改
lazy from ..ui_基础界面组件 import 文本抽取器#标题和摘要
lazy from ..ui_基础界面组件 import 按钮,按钮所有样式 as 按钮样式
lazy from ..ui_基础界面组件 import 状态点标记,状态点所有样式 as 状态点样式
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_渲染器 import 页面节点工具
lazy from .约定.槽位 import 计划审阅,计划审阅于
lazy from .样式_计划审阅面板 import 样式模块,所有样式 as 面板样式

__all__=['计划审阅面板','所有样式']

所有样式=(*面板样式,*按钮样式,*状态点样式)


class 计划审阅面板(组件):
    '一次计划决定。忙态与失败句留实例，卡片每轮由描述重建'
    __样式表__=所有样式
    必需份额=('matched','renderSlot')

    def __init__(自身,属性:dict):
        '本地只有这一个决定还没结束时的忙态与失败句'
        super().__init__(属性)
        自身.忙碌=False
        自身.错误=None

    def 审阅(自身)->计划审阅:
        '''这一轮要审的计划。
        撰写器只在能收窄时才选这个呈现，收不出计划说明选错了呈现。'''
        审阅=计划审阅于(自身.属性['matched'].questions)
        if 审阅 is None:
            raise TypeError('计划审阅面板要用在能收窄的提问上')
        return 审阅

    def 渲染(自身)->object:
        '状态条、摘要与页脚三段，根就是卡片本身'
        审阅=自身.审阅()
        标题=文本抽取器.抽取(审阅.计划,{'mode':'first-line'})
        段落=文本抽取器.抽取(审阅.计划,{'mode':'first-paragraph'})
        if 段落==标题:
            段落=''
        摘要子=[h3({'class':'title','data-dsh-css':样式模块},text(标题))]
        if 段落!='':
            摘要子.append(p({'class':'description','data-dsh-css':样式模块},
                text(段落)))
        条=div({'class':'strip','data-dsh-css':样式模块},
            状态点标记(状态='ongoing' if 自身.忙碌 else 'warning'),
            text('计划待审'),
            *自身.动作槽())
        反馈子=[]
        if 自身.错误 is not None:
            反馈子.append(text(自身.错误))
        脚=div({'class':'footer','data-dsh-css':样式模块},
            div({'class':'feedback','data-dsh-css':样式模块,'role':'status'},
                *反馈子),
            div({'class':'actions','data-dsh-css':样式模块},
                自身.改钮(),自身.同意钮(审阅)))
        return section({
            'class':'card',
            'data-dsh-css':样式模块,
            'aria-label':审阅.问题,
            'aria-busy':'true' if 自身.忙碌 else 'false',
        },条,div({'class':'summary','data-dsh-css':样式模块},*摘要子),脚)

    def 动作槽(自身)->list:
        '子槽交回的节点。每轮都把这一份份额交给它，槽才按这份计划重算'
        待=自身.属性['matched']
        审阅=自身.审阅()
        return 页面节点工具.收集节点(自身.属性['renderSlot']('conversation.plan-review.actions',{
            'review':审阅.作槽份额(),
            'requestKey':待.key,
        }))

    def 改钮(自身)->object:
        '要求修改：只收起，不送答案'
        return 按钮(
            '要求修改',
            变体='outline',
            禁用=自身.忙碌,
            附加类='discuss',
            图标=具名图标.编辑16({'size':14}),
            按下=自身.点击_修改按钮,
            额外属性={'data-dsh-css':样式模块},
        )

    def 同意钮(自身,审阅:计划审阅)->object:
        '同意执行。选项说明当悬停提示'
        额外={'data-dsh-css':样式模块}
        if 审阅.同意.说明 is not None:
            额外['title']=审阅.同意.说明
        return 按钮(
            '同意执行',
            变体='primary',
            禁用=自身.忙碌,
            按下=自身.点击_同意按钮,
            额外属性=额外,
        )

    def 结算(自身,送出:可调用,远程:bool=False):
        '先禁用。远程成功后再收起面板。失败则恢复并显示原因'
        自身.忙碌=True
        自身.错误=None
        自身.刷新()
        try:
            送出()
        except Exception as 原因:
            自身.忙碌=False
            自身.错误=str(原因)
            自身.刷新()
            return
        if not 远程:
            return
        自身.忙碌=False
        自身.刷新()
        try:
            自身.属性['matched'].收起()
        except Exception:
            #答案已经送出，只是面板没关上；把这句话留在反馈行
            自身.错误='回答已发送；面板未能关闭。'
            自身.刷新()

    def 决定(自身,标签:str):
        '把这个选项当作整份答案送出'
        待=自身.属性['matched']
        审阅=自身.审阅()
        远程=待.读快照().通道=='rpc'
        def 送出():
            '送出这一条选择'
            待.作答({'answers':[{'id':审阅.编号,'selected':[标签]}]})
        自身.结算(送出,远程)

    def 点击_修改按钮(自身):
        '收起审阅，回到输入框改计划'
        待=自身.属性['matched']
        def 送出():
            '只收起，不送答案'
            待.收起()
        自身.结算(送出)

    def 点击_同意按钮(自身):
        '同意执行'
        审阅=自身.审阅()
        自身.决定(审阅.同意.标签)
