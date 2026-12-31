'受控打开的对话框与风险确认。整棵描述重建，Escape 与焦点交给模态层'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from dataclasses import replace as 替换
lazy from pywebbridge import JavaScript对象
lazy from pywebbridge.元素 import button,div,span,元素
lazy from ..组件 import 组件
lazy from ..原语控件.按钮 import 按钮
lazy from ..原语控件.状态与动效 import 复选框标记
lazy from ..品牌与图标.图标与画稿 import 材料图标
lazy from ..样式_模态 import 样式模块,所有样式 as 模态样式表
lazy from ..样式_风险确认 import 样式模块 as 风险样式模块,所有样式 as 风险样式表

__all__=[
    '模态',
    '所有样式','样式模块','风险确认','风险确认样式表',
]

所有样式=模态样式表


@数据类(frozen=True)
class 模态规格:
    '一轮对话框的只读形状。渲染只读这里'
    打开:bool
    无头:bool
    标题:object
    关闭文案:object
    说明:object
    正文:object
    页脚:object
    关闭:object
    类名:str
    内容类:str

    @classmethod
    def 从份额(类,份额:dict)->模态规格:
        '''外部份额只在这里读一次。
        属性不是 dict 时抛 TypeError。
        open 缺席或为 False 时关上，其它值（含 None）打开。
        headless 只有 True 才拿掉标题和说明。
        title 缺席或为 None 时是空串。
        closeLabel 缺席、None 或空串时是「关闭」。
        description、children、footer、onClose 缺席或为 None 时没有。
        class、contentClassName 缺席、None 或空串时不加。
        页面、window、parent 不进规格。
        '''
        if type(份额) is not dict:
            raise TypeError('模态份额必须是 dict')
        标题=份额.get('title')
        关文=份额.get('closeLabel')
        类名=份额.get('class')
        内容类=份额.get('contentClassName')
        return 类(
            打开='open' in 份额 and 份额['open'] is not False,
            无头=份额.get('headless') is True,
            标题='' if 标题 is None else 标题,
            关闭文案='关闭' if 关文 in (None,'') else 关文,
            说明=份额.get('description'),
            正文=份额.get('children'),
            页脚=份额.get('footer'),
            关闭=份额.get('onClose'),
            类名=类名 if type(类名) is str and 类名!='' else '',
            内容类=内容类 if type(内容类) is str and 内容类!='' else '',
        )

    @staticmethod
    def 展开描述(内容:object)->list:
        '字符串包成 span，列表摊平，元素描述和页面节点原样放进树'
        if 内容 is None:
            return []
        if type(内容) is str:
            return [span({},内容)]
        if type(内容) is list or type(内容) is tuple:
            结果=[]
            for 项 in 内容:
                for 块 in 模态规格.展开描述(项):
                    结果.append(块)
            return 结果
        return [内容]

    def 拼对话框(自身,点击_关闭按钮:可调用,正文:object=None,页脚:object=None)->list:
        '遮罩和对话框。正文、页脚不传就用规格里的那一份'
        if 正文 is None:
            正文=自身.正文
        if 页脚 is None:
            页脚=自身.页脚
        块=[]
        #有头时先收标题、关闭钮和说明
        if 自身.无头 is not True:
            头子=[]
            if type(自身.标题) is str:
                if 自身.标题!='':
                    头子.append(div({
                        'class':'title',
                        'data-dsh-css':样式模块,
                    },自身.标题))
            elif 自身.标题 is not None:
                for 块头 in 模态规格.展开描述(自身.标题):
                    头子.append(块头)
            头子.append(button({
                'type':'button',
                'class':'close',
                'data-dsh-css':样式模块,
                '被点击时':点击_关闭按钮,
            },自身.关闭文案))
            块.append(div({
                'class':'header',
                'data-dsh-css':样式模块,
            },*头子))
            if type(自身.说明) is str:
                if 自身.说明!='':
                    块.append(div({
                        'class':'description',
                        'data-dsh-css':样式模块,
                    },自身.说明))
            elif 自身.说明 is not None:
                for 块述 in 模态规格.展开描述(自身.说明):
                    块.append(块述)
        #正文始终在，页脚有才接
        块.append(div({
            'class':'body',
            'data-dsh-css':样式模块,
        },*模态规格.展开描述(正文)))
        if 页脚 is not None:
            块.append(div({
                'class':'footer',
                'data-dsh-css':样式模块,
            },*模态规格.展开描述(页脚)))
        类名='dialog'
        if 自身.类名!='':
            类名=类名+' '+自身.类名
        内容类='content'
        if 自身.内容类!='':
            内容类=内容类+' '+自身.内容类
        对话属性={
            'class':类名,
            'data-dsh-css':样式模块,
            'role':'dialog',
            'aria-modal':'true',
            'tabindex':'-1',
            'data-对话框':'',
        }
        if type(自身.标题) is str and 自身.标题!='':
            对话属性['aria-label']=自身.标题
        遮罩=div({
            'class':'mask',
            'data-dsh-css':样式模块,
            'aria-hidden':'true',
        })
        对话=div(对话属性,div({
            'class':内容类,
            'data-dsh-css':样式模块,
        },*块))
        return [遮罩,对话]


class 模态根(div):
    '遮罩壳。关着是一个空壳，开着整棵遮罩与对话框'
    def __init__(自身,规格:模态规格,关闭按钮:可调用,正文:object=None,页脚:object=None):
        '正文与页脚不传就用规格里的那一份'
        属性={'class':'root','data-dsh-css':样式模块}
        if 规格.打开 is not True:
            属性['hidden']=True
            super().__init__(属性)
            return
        super().__init__(属性,*规格.拼对话框(关闭按钮,正文,页脚))


class 模态(组件):
    '业主用 open 开关。关着只交一个隐藏的根，开着交出遮罩与对话框'
    __样式表__=模态样式表

    def 读取规格(自身)->模态规格:
        '这一轮的模态规格。子类换自己的读法'
        return 模态规格.从份额(自身.属性)

    def 取模态(自身)->模态规格:
        '对话框规格。子类包了一层时从里面取'
        return 自身.读取规格()

    def 渲染(自身)->元素:
        '整棵遮罩壳，正文与页脚取规格里的那一份'
        return 模态根(自身.取模态(),自身.点击_关闭按钮)

    def 点击_关闭按钮(自身,_事件:JavaScript对象|None=None):
        自身.关闭()

    def 关闭(自身):
        '把关闭交给业主。没有回调就什么都不做'
        回调=自身.取模态().关闭
        if 回调 is not None:
            回调()


风险确认样式表=tuple(模态样式表)+tuple(风险样式表)


@数据类(frozen=True)
class 风险规格:
    '一轮风险确认的只读形状。对话框外壳在模态字段里'
    模态:object
    已经勾选:bool
    禁用:bool
    勾选文案:str
    说明:object
    变更:object
    取消文案:object
    确认文案:object
    取消:object
    确认:object

    @classmethod
    def 从份额(类,份额:dict)->风险规格:
        '''外部份额只在这里读一次。
        属性不是 dict 时抛 TypeError。
        open、title、closeLabel、class 的缺省跟模态相同。
        description 缺席或为 None 时警告里没有说明。
        acknowledgeLabel 不是字符串时勾选文字是空串。
        acknowledged 只有 True 算已勾选，缺席算未勾选。
        disabled 为真时勾选和确认都不可用，缺席不算禁用。
        cancelLabel、confirmLabel、onCancel、onConfirm、
        onAcknowledgedChange 缺席时没有。
        外壳类名固定带 confirmation，内容类名固定带 confirmationContent。
        parent、window、页面不进规格。
        '''
        if type(份额) is not dict:
            raise TypeError('风险确认份额必须是 dict')
        外壳=模态规格.从份额(份额)
        类名='confirmation'
        if 外壳.类名!='':
            类名=类名+' '+外壳.类名
        内容类='confirmationContent'
        if 外壳.内容类!='':
            内容类=内容类+' '+外壳.内容类
        取消=None
        if 'onCancel' in 份额:
            取消=份额['onCancel']
        外壳=替换(
            外壳,
            无头=False,
            说明=None,
            正文=None,
            页脚=None,
            关闭=取消,
            类名=类名,
            内容类=内容类,
        )
        勾文=份额.get('acknowledgeLabel')
        return 类(
            模态=外壳,
            已经勾选=份额.get('acknowledged') is True,
            禁用=bool(份额.get('disabled')),
            勾选文案=勾文 if type(勾文) is str else '',
            说明=份额.get('description'),
            变更=份额.get('onAcknowledgedChange'),
            取消文案=份额.get('cancelLabel'),
            确认文案=份额.get('confirmLabel'),
            取消=份额.get('onCancel'),
            确认=份额.get('onConfirm'),
        )


class 风险确认(模态):
    '业主控制是否已勾选。未勾选或禁用时确认按钮不可按'
    __样式表__=tuple(模态样式表)+tuple(风险样式表)

    def 读取规格(自身)->风险规格:
        '这一轮的风险规格，外壳仍是一份模态规格'
        return 风险规格.从份额(自身.属性)

    def 取模态(自身)->模态规格:
        '对话框外壳'
        return 自身.读取规格().模态

    def 点击_取消按钮(自身,_事件:JavaScript对象|None=None):
        '取消。关闭钮和 Escape 走外壳上的同一回调'
        回调=自身.读取规格().取消
        if 回调 is not None:
            回调()

    def 点击_确认按钮(自身,_事件:JavaScript对象|None=None):
        回调=自身.读取规格().确认
        if 回调 is not None:
            回调()

    def 渲染(自身)->元素:
        '整棵遮罩壳，正文是警告与勾选，页脚是取消与确认'
        规格=自身.读取规格()
        #警告图标和说明先收成一块
        警告子=[材料图标('warning')]
        if type(规格.说明) is str:
            if 规格.说明!='':
                警告子.append(span({},规格.说明))
        elif 规格.说明 is not None:
            for 块 in 模态规格.展开描述(规格.说明):
                警告子.append(块)

        def 勾选变了(勾着:bool):
            '把这次勾选交给业主。新值来自变更事件，不从标记读回'
            回调=规格.变更
            if 回调 is not None:
                回调(勾着)

        勾=复选框标记(
            规格.勾选文案,
            规格.已经勾选 is True,
            规格.禁用 is True,
            附加类='风险勾',
            变更=勾选变了,
            模态自动聚焦=True,
        )
        体=div({
            'class':'风险确认',
            'data-dsh-css':风险样式模块,
        },div({
            'class':'风险警告',
            'data-dsh-css':风险样式模块,
        },*警告子),勾)
        #未勾选或禁用时确认不可按
        要禁=规格.禁用 is True or 规格.已经勾选 is not True
        脚=(
            按钮(
                子节点=规格.取消文案,
                变体='outline',
                附加类='modalAction',
                按下=自身.点击_取消按钮,
            ),
            按钮(
                子节点=规格.确认文案,
                变体='primary',
                附加类='confirmAction',
                禁用=要禁,
                按下=自身.点击_确认按钮,
            ),
        )
        return 模态根(规格.模态,自身.点击_关闭按钮,体,脚)
