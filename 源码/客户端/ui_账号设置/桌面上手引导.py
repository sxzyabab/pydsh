'串起欢迎、额度、用途、过程和确认，以及共享的充值页'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,footer,section,span,元素
lazy from ..ui_基础界面组件 import 按钮
lazy from ..ui_基础界面组件 import 组件
lazy from .上手引导余额 import 上手引导余额工具
lazy from .上手引导状态 import 引导变了
lazy from .登记环境 import 账号变了
lazy from .上手引导表面 import 上手引导表面
lazy from .上手引导欢迎步 import 上手引导欢迎步
lazy from .上手引导额度步 import 上手引导额度步
lazy from .上手引导目的步 import 上手引导目的步
lazy from .上手引导过程步 import 上手引导过程步
lazy from .上手引导确认 import 上手引导确认
lazy from .上手引导插图 import 插图地址工具
lazy from .桌面上手引导流程 import 页名
lazy from .样式_桌面上手引导 import 样式模块,所有样式

__all__=['桌面上手引导','所有样式']


@数据类(frozen=True)
class 引导步本轮:
    '这一步显示名、是否在载入、忙、能不能充值，以及原始状态和进度'
    载入:bool
    显示步:object
    当前步:object
    是否忙碌:bool
    是否能充值:bool
    状态:object
    进度:object


步类表=frozendict({
    'welcome':上手引导欢迎步,
    'credit':上手引导额度步,
    'purpose':上手引导目的步,
    'process':上手引导过程步,
})


class 桌面上手引导(组件):
    '当前这一步的页面，以及跳过时的确认'
    必需份额=('state','account','update','complete','retry','exiting','openPlatformPage')
    __样式表__=所有样式
    __监听事件__=(引导变了,账号变了)#父级刷新不带着子级走，步骤变化靠这两条自己醒

    def __init__(自身,属性:dict):
        '退出、确认框与充值占用都留在实例上'
        super().__init__(属性)
        自身.放开充值=None
        自身.对话框=None
        自身.本轮=None

    def 进度(自身,属性:dict)->dict:
        '当前状态里的进度'
        状态=属性.get('state')
        if isinstance(状态,dict) and isinstance(状态.get('progress'),dict):
            return 状态['progress']
        return {'step':'welcome','purpose':None,'process':None}

    def 充值(自身):
        '打开共享的充值页'
        自身.对话框=None
        if 自身.放开充值 is not None:
            自身.放开充值()
        打开=自身.属性.get('openPlatformPage')
        if 打开 is None:
            自身.放开充值=None
            return

        def 结束(_原因:object=None):
            '这次充值不再占有页面'
            自身.放开充值=None

        自身.放开充值=打开('top-up',结束)

    def 稍后(自身):
        '没有额度就先确认，否则去用途'
        账号=自身.属性.get('account') if isinstance(自身.属性.get('account'),dict) else {}
        细节=账号.get('details') if isinstance(账号.get('details'),dict) else {}
        余额=细节.get('balance')
        if isinstance(余额,dict) and 余额.get('status')=='ready' and not 上手引导余额工具.有上手引导额度(余额):
            自身.对话框='credit'
        else:
            自身.去('purpose')
        自身.刷新()

    def 去(自身,步:str):
        '写入下一步'
        更新=自身.属性.get('update')
        if 更新 is not None:
            更新({'step':步})

    def 读本轮(自身)->引导步本轮:
        '算这一轮显示哪一步、要不要确认框'
        属性=自身.属性
        状态=属性.get('state') if isinstance(属性.get('state'),dict) else {}
        进度=自身.进度(属性)
        显示步=进度.get('step')
        可见=状态.get('visible')
        载入中=可见 and 状态.get('status')=='loading'
        忙=状态.get('status') in ('loading','saving') or 属性.get('exiting') is True
        return 引导步本轮(
            载入=载入中,
            显示步=显示步,
            当前步=None if (载入中 or not 可见 or 页名.get(显示步) is None) else 显示步,
            是否忙碌=忙,
            是否能充值=属性.get('openPlatformPage') is not None,
            状态=状态,
            进度=进度,
        )

    def 步材料(自身,步:str,本轮:引导步本轮)->dict:
        '这一步要的回调与数据'
        #欢迎去额度。额度可以充值或稍后。办公直接结束，其余去过程
        属性=自身.属性
        份额={'busy':本轮.是否忙碌}
        if 步=='welcome':
            def 开始():
                '去额度页'
                自身.去('credit')
            份额['onStart']=开始
            return 份额
        if 步=='credit':
            def 继续():
                '去用途'
                自身.去('purpose')

            def 去充值():
                '打开充值'
                自身.充值()
                自身.刷新()

            def 稍后():
                '决定要不要确认'
                自身.稍后()
            份额['funded']=本轮.状态.get('creditFunded')
            份额['canRecharge']=本轮.是否能充值
            份额['onContinue']=继续
            份额['onRecharge']=去充值
            份额['onLater']=稍后
            return 份额
        if 步=='purpose':
            def 选择(值:object):
                '写入用途'
                更新=属性.get('update')
                if 更新 is not None:
                    更新({'purpose':值})

            def 继续():
                '办公直接完成，否则去过程'
                if 本轮.进度.get('purpose')=='office':
                    完成=属性.get('complete')
                    if 完成 is not None:
                        完成('completed')
                else:
                    自身.去('process')
            份额['purpose']=本轮.进度.get('purpose')
            份额['onSelect']=选择
            份额['onContinue']=继续
            return 份额

        def 选择(值:object):
            '写入过程'
            更新=属性.get('update')
            if 更新 is not None:
                更新({'process':值})

        def 完成步():
            '进入应用'
            完成=属性.get('complete')
            if 完成 is not None:
                完成('completed')
        份额['process']=本轮.进度.get('process')
        份额['onSelect']=选择
        份额['onComplete']=完成步
        return 份额

    def 步坑名(自身,本轮:引导步本轮)->str:
        '当前步子组件的标识。步组件自己听 引导变了，标识不必带内容签名'
        return '步:'+str(本轮.当前步)

    def 确认坑名(自身,本轮:引导步本轮)->str:
        '确认框子组件的标识。种类来自父级本地状态，标识必须带上它'
        return '确认:'+str(自身.对话框)

    def 子组件(自身)->tuple:
        '当前步与可选的确认框'
        本轮=自身.读本轮()
        自身.本轮=本轮
        步=本轮.当前步
        if 步 is None:
            return ()
        声明=[(自身.步坑名(本轮),步类表[步],自身.步材料(步,本轮))]
        if 自身.对话框 is not None:
            声明.append((自身.确认坑名(本轮),上手引导确认,自身.确认属性(本轮)))
        return tuple(声明)

    def 确认属性(自身,本轮:引导步本轮)->dict:
        '确认框这一轮的份额'

        def 知道():
            '知道了，去用途'
            自身.对话框=None
            自身.去('purpose')
            自身.刷新()

        def 去充():
            '弹窗里去充值'
            自身.充值()
            自身.刷新()

        def 跳过完成():
            '跳过并关框'
            完成=自身.属性.get('complete')

            def 已完(_值:object=None):
                '写完再关'
                自身.对话框=None
                自身.刷新()
            if 完成 is None:
                已完()
            else:
                完成('skipped')
                已完()

        #跳过写成 skipped。知道了去用途，其余只关框
        def 关():
            '关闭确认'
            自身.对话框=None
            自身.刷新()

        def 继续设置():
            '留下继续设置'
            自身.对话框=None
            自身.刷新()
        return {
            'kind':自身.对话框,
            'busy':本轮.是否忙碌,
            'canRecharge':本轮.是否能充值,
            'onClose':关,
            'onContinueSetup':继续设置,
            'onContinue':知道,
            'onRecharge':去充,
            'onSkip':跳过完成,
        }

    def 渲染(自身)->元素:
        '整页遮罩。载入中只有一句，其余是当前步与可选的确认框'
        本轮=自身.本轮
        if 本轮 is None:
            本轮=自身.读本轮()
        属性=自身.属性
        退出=属性.get('exiting')
        步=本轮.当前步
        if 本轮.载入:
            return 上手引导表面(
                div({'data-dsh-css':样式模块,'class':'loading','role':'status'},
                    '正在加载设置…'),
                False)
        if 步 is None:
            return span({'style':'display:contents'})
        节类='page'
        if 自身.对话框 is not None:
            节类=节类+' blurred'
        节子=[自身.取坑(自身.步坑名(本轮)),自身.计算状态与动作(本轮)]
        节=section({
            'data-dsh-css':样式模块,
            'class':节类,
            'data-desktop-onboarding':步,
            'lang':本轮.状态.get('lang'),
            'aria-labelledby':'desktop-onboarding-title',
            'aria-busy':'true' if 本轮.是否忙碌 else 'false',
        },*节子)
        根子=[上手引导表面(节,退出)]
        if 自身.对话框 is not None:
            确认坑=自身.取坑(自身.确认坑名(本轮))
            if 确认坑 is not None:
                根子.append(确认坑)
        return span({'style':'display:contents'},*根子)

    def 计算状态与动作(自身,本轮:引导步本轮)->元素:
        '写失败的提示条与上一步、跳过'
        属性=自身.属性
        块=[]
        if 本轮.状态.get('error') is not None:
            def 重试():
                '再写一次'
                回调=属性.get('retry')
                if 回调 is not None:
                    回调()
            块.append(div({'data-dsh-css':样式模块,'class':'status','role':'alert'},
                span({},'未能保存设置，请重试。'),
                按钮(子节点='重试',禁用=本轮.是否忙碌,按下=重试),
            ))
        #欢迎步没有上一步。额度页的跳过单独确认
        if 本轮.显示步=='welcome':
            return div({'style':'display:contents'},*块)

        def 返回(_事件:object=None):
            '回到上一步'
            if 本轮.显示步=='credit':
                自身.去('welcome')
            elif 本轮.显示步=='purpose':
                自身.去('credit')
            else:
                自身.去('purpose')

        def 跳过(_事件:object=None):
            '额度页和后面的跳过分开确认'
            自身.对话框='credit-skip' if 本轮.显示步=='credit' else 'skip'
            自身.刷新()
        返回属性={'type':'button','被点击时':返回}
        跳过属性={'type':'button','被点击时':跳过}
        if 本轮.是否忙碌:
            返回属性['disabled']=True
            跳过属性['disabled']=True
        返回钮=button(返回属性,
            span({'data-dsh-css':样式模块,'class':'backIcon','aria-hidden':'true'},样式={
                'mask-image':'url('+插图地址工具.图地址('onboarding-back.svg')+')',
            }),
            '上一步',
        )
        块.append(footer({'data-dsh-css':样式模块,'class':'navigation'},
            返回钮,button(跳过属性,'跳过')))
        return div({'style':'display:contents'},*块)

    def 拆除(自身):
        '放开充值页'
        if 自身.放开充值 is not None:
            自身.放开充值()
            自身.放开充值=None
        super().拆除()
