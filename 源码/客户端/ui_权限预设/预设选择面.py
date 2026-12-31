'新会话默认权限行与撰写器上的权限切换按钮。两者共用选择面，差别只在档从哪来、当前值从哪来、选中后做什么。'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import button,div,span
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_基础界面组件 import 描边图标集
lazy from ..ui_基础界面组件 import 权限画稿
lazy from ..ui_基础界面组件 import 菜单
lazy from ..ui_基础界面组件 import 风险确认
lazy from .呈现 import 完全权限预设,自动审查预设,呈现工具
lazy from .目录 import 目录变了,目录失效了
lazy from .默认权限设置 import 权限设置变了
lazy from .样式_默认权限行 import 样式模块 as 行样式模块,所有样式 as 默认权限行样式表
lazy from .样式_权限切换按钮 import 样式模块 as 按钮样式模块,所有样式 as 权限切换按钮样式表
if 仅类型检查:
    from .目录 import 权限预设条目


@数据类(frozen=True)
class 菜单方位:
    '菜单相对触发钮的侧和齐'
    弹出侧:str
    对齐:str


__all__=[
    '预设选择面','默认权限行','默认权限行份额',
    '权限切换按钮','权限切换按钮份额',
    '预设选择面工具','会话投影变了',
    '默认权限触发按钮','权限切换触发按钮',
]

会话投影变了='session/projections-invalidated'#内核投影面作废时广播，界面按名字订阅

档位图标表=frozendict({#设计集内的四个档各有图标，集外的宿主预设没有
    'read-only':权限画稿.只读,
    'workspace-write':权限画稿.工作区写,
    完全权限预设:权限画稿.完全访问,
    自动审查预设:权限画稿.自动审阅,
})


class 预设选择面工具:
    '选择面共用的档位图标、会话当前值与份额读取'

    @staticmethod
    def 新建档位图标(标识:str|None)->object:
        '该档的图标。设计集外的宿主预设没有图标'
        工厂=档位图标表.get(标识)
        return None if 工厂 is None else 工厂({})

    @staticmethod
    def 读会话权限当前值(会话面:object,会话标识:object)->str|None:
        '这场会话的权限投影当前值。会话没物化、没有这份投影或值不是非空字符串时返回 None'
        绑定=会话面.binding(会话标识)
        if 绑定 is None:
            return None
        快照=绑定.session.projections.面('permissions').取快照()
        if 快照 is None:
            return None
        当前值=快照['currentValue']
        return None if type(当前值) is not str or 当前值=='' else 当前值

    @staticmethod
    def 读默认权限行份额(属性:object)->默认权限行份额:
        '份额只在这里读一次。控制器缺席时抛 KeyError'
        if type(属性) is not dict:
            raise TypeError('默认权限行份额必须是 dict')
        return 默认权限行份额(
            控制器=属性['控制器'],
            加载=属性.get('加载'),
            选定=属性.get('选定'),
        )

    @staticmethod
    def 读权限切换按钮份额(属性:object)->权限切换按钮份额:
        '份额只在这里读一次。目录、会话面与会话标识缺席时抛 KeyError'
        if type(属性) is not dict:
            raise TypeError('权限切换按钮份额必须是 dict')
        return 权限切换按钮份额(
            目录=属性['目录'],
            会话面=属性['会话面'],
            会话标识=属性['会话标识'],
            选择=属性.get('select'),
            锁定=属性.get('locked') is True,
        )


class 预设选择面(组件):
    '触发钮、菜单与风险确认。子类只供档和提交'
    必需份额=()

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只记开合、确认、挑选中的档，以及渲染按名取的菜单坑和确认坑'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.打开=False
        自身.已认=False
        自身.确认预设=None
        自身.挑选=None
        自身.菜单坑名=None
        自身.确认坑名=None

    def 可用(自身)->bool:
        '这一轮能不能画出选择面。不能时整颗不占画面'
        raise NotImplementedError(type(自身).__name__+' 没有实现 可用')

    def 计算档条目(自身)->list:
        '菜单里的一档一项，每项是 id 与 label，可选 icon。顺序就是显示顺序'
        raise NotImplementedError(type(自身).__name__+' 没有实现 计算档条目')

    def 读当前值(自身)->str|None:
        '当前生效的那一档标识。None 表示这一轮不画'
        raise NotImplementedError(type(自身).__name__+' 没有实现 读当前值')

    def 处于禁用(自身)->bool:
        '除了忙碌之外的禁用条件。忙碌由共用体自己算'
        raise NotImplementedError(type(自身).__name__+' 没有实现 处于禁用')

    def 提交选定(自身,标识:str):
        '把这一档交出去。行写设置，按钮走命令，成功与否各自收敛'
        raise NotImplementedError(type(自身).__name__+' 没有实现 提交选定')

    def 需要确认(自身,标识:str)->bool:
        '这一档要不要先过风险确认'
        raise NotImplementedError(type(自身).__name__+' 没有实现 需要确认')

    def 读确认说明(自身)->str:
        '风险确认正文。两个面说的是两种生效范围，所以文案不同'
        raise NotImplementedError(type(自身).__name__+' 没有实现 读确认说明')

    def 处于确认禁用(自身)->bool:
        '确认框里勾选与启用是否不可按'
        raise NotImplementedError(type(自身).__name__+' 没有实现 处于确认禁用')

    def 菜单摆放(自身)->菜单方位:
        '菜单相对锚的侧与对齐'
        raise NotImplementedError(type(自身).__name__+' 没有实现 菜单摆放')

    def 新建触发钮(自身)->object:
        '触发钮这一轮的整棵描述。子类交回自己那颗元素实例'
        raise NotImplementedError(type(自身).__name__+' 没有实现 新建触发钮')

    def 重读状态(自身):
        '每轮提交前刷新一次。子类在这里读自己的快照'
        raise NotImplementedError(type(自身).__name__+' 没有实现 重读状态')

    def 读显示值(自身)->str|None:
        '挑选中的那一档先顶上，提交完成之后由真实值接管'
        挑选=自身.挑选
        if 挑选 is not None:
            return 挑选
        return 自身.读当前值()

    def 处于忙碌(自身)->bool:
        '挑选中或正在确认时触发钮不可按'
        return 自身.挑选 is not None or 自身.确认预设 is not None

    def 子组件(自身)->tuple:
        '开着才建菜单，确认中才建风险确认。两者内容全由本层派生，标识带上这一轮的签名'
        自身.重读状态()
        if 自身.可用() is not True:
            return ()
        自身.菜单坑名=None
        自身.确认坑名=None
        if 自身.确认预设 is not None:
            自身.确认坑名='确认'+str((自身.确认预设,自身.已认,自身.处于确认禁用()))
            return ((自身.确认坑名,风险确认,自身.计算确认份额()),)
        if 自身.打开 is True:
            自身.菜单坑名='菜单'+str((自身.读显示值(),len(自身.计算档条目()),自身.处于禁用()))
            return ((自身.菜单坑名,菜单,自身.计算菜单份额()),)
        return ()

    def 计算菜单份额(自身)->dict:
        '一档一项。锚是这一轮触发钮的描述，菜单把它收进自己的根'
        摆放=自身.菜单摆放()
        return {
            'open':True,
            'items':自身.计算档条目(),
            'selectedId':自身.读显示值(),
            'onSelect':自身.选定,
            'onClose':自身.收起菜单,
            'side':摆放.弹出侧,
            'align':摆放.对齐,
            'anchor':自身.新建触发钮(),
        }

    def 计算确认份额(自身)->dict:
        '风险确认的份额。文案随档与作用域变，其余固定'
        if 自身.确认预设==自动审查预设:
            标题='确认启用自动审查（实验）？'
            说明='自动审查不使用沙箱。每次原生工具调用和 PTC 内层调用前，都会由与当前 agent 相同的模型进行审查；审查拒绝的调用由你批准或拒绝。此功能仍属实验性，可能误放行或误拒绝，并会消耗额外 token。'
            已认='我已了解这些风险，并愿意继续'
            启用='启用自动审查'
        else:
            标题='确认启用完全权限？'
            说明=自身.读确认说明()
            已认='我已了解风险，并愿意继续'
            启用='启用完全权限'
        return {
            'open':True,
            'title':标题,
            'description':说明,
            'acknowledgeLabel':已认,
            'cancelLabel':'取消',
            'closeLabel':'关闭',
            'confirmLabel':启用,
            'acknowledged':自身.已认,
            'disabled':自身.处于确认禁用(),
            'onAcknowledgedChange':自身.改认,
            'onCancel':自身.关确认框,
            'onConfirm':自身.执行确认,
        }

    def 触发布(自身)->object:
        '菜单开着时交出菜单坑，否则交出触发钮'
        if 自身.菜单坑名 is None:
            return 自身.新建触发钮()
        坑=自身.取坑(自身.菜单坑名)
        if 坑 is not None:
            return 坑
        return 自身.新建触发钮()

    def 装层(自身)->list:
        '触发钮或菜单在前，确认框按需接在后面'
        列=[自身.触发布()]
        if 自身.确认坑名 is not None:
            确认坑=自身.取坑(自身.确认坑名)
            if 确认坑 is not None:
                列.append(确认坑)
        return 列

    def 选定(自身,标识:str):
        '点一档。还是当前值就只关上；要确认的先拦一道'
        自身.打开=False
        if 标识==自身.读显示值():
            自身.刷新()
            return
        if 自身.需要确认(标识) is True:
            自身.已认=False
            自身.确认预设=标识
            自身.刷新()
            return
        自身.执行提交(标识)

    def 执行提交(自身,标识:str):
        '记下正在提交的档，交出去之后清掉。失败由桥的调用通道报出'
        自身.挑选=标识
        自身.刷新()
        try:
            自身.提交选定(标识)
        finally:
            自身.挑选=None
            自身.刷新()

    def 点击_触发按钮(自身,_事件:object=None):
        '打开或关上菜单'
        自身.打开=自身.打开 is not True
        自身.刷新()

    def 收起菜单(自身):
        '菜单要求关上'
        自身.打开=False
        自身.刷新()

    def 改认(自身,新值:object):
        '勾选风险确认'
        自身.已认=新值 is True
        自身.刷新()

    def 关确认框(自身):
        '取消风险确认'
        自身.已认=False
        自身.确认预设=None
        自身.刷新()

    def 执行确认(自身):
        '确认后提交这一档'
        标识=自身.确认预设
        自身.已认=False
        自身.确认预设=None
        if 标识 is None:
            自身.刷新()
            return
        自身.执行提交(标识)

@数据类(frozen=True)
class 默认权限行份额:
    '这一行要读的控制器与两个动作。动作缺席时不响应'
    控制器:object
    加载:object|None=None
    选定:object|None=None


class 默认权限触发按钮(button):
    '新会话默认权限那一行的触发钮：当前标签与下折箭头'
    def __init__(自身,页面:默认权限行):
        属性={
            'type':'button',
            'class':'selector',
            'data-dsh-css':行样式模块,
            'aria-haspopup':'menu',
            'aria-expanded':'true' if 页面.打开 else 'false',
            '被点击时':页面.点击_触发按钮,
        }
        if 页面.处于忙碌() is True or 页面.处于禁用() is True:
            属性['disabled']=True
        super().__init__(属性,
            span({'class':'selectorLabel','data-dsh-css':行样式模块},
                页面.读当前标签()),
            span({'class':'chevron','data-dsh-css':行样式模块},
                描边图标集.下箭头({})),
        )


class 默认权限行(预设选择面):
    '新会话默认权限。宿主没有这项设置时整行不占画面'
    __样式表__=默认权限行样式表
    必需份额=('控制器',)
    __监听事件__=(权限设置变了,)
    说明文字='选择新会话的默认权限模式'

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '第一次构造就请宿主读一次目录。此时事件登记还没挂，广播不会回到自己'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.份额=预设选择面工具.读默认权限行份额(合并)
        自身.本轮状态=None
        加载=自身.份额.加载
        if 加载 is not None:
            加载()

    def 重读状态(自身):
        '读一次控制器快照，并把不再成立的开合与确认收掉'
        自身.份额=预设选择面工具.读默认权限行份额(自身.属性)
        状态=自身.份额.控制器.读快照()
        自身.本轮状态=状态
        if 状态.可用() is not True or 状态.可写 is not True:
            自身.打开=False
            自身.已认=False
            自身.确认预设=None

    def 可用(自身)->bool:
        '宿主没有这项设置时整行不占画面'
        return 自身.本轮状态 is not None and 自身.本轮状态.可用() is True

    def 读当前值(自身)->str|None:
        '这一行的当前默认档'
        return None if 自身.本轮状态 is None else 自身.本轮状态.当前值

    def 计算档条目(自身)->list:
        '行里的档来自控制器的默认选项，没有图标也没有实验徽标'
        状态=自身.本轮状态
        if 状态 is None:
            return []
        return [{'id':项.标识,'label':项.标签} for 项 in 状态.选项]

    def 处于禁用(自身)->bool:
        '不可写或没有可选档时不可按'
        状态=自身.本轮状态
        if 状态 is None:
            return True
        return 状态.可写 is not True or len(状态.选项)==0

    def 需要确认(自身,标识:str)->bool:
        '只有完全权限要过风险确认'
        return 标识==完全权限预设

    def 读确认说明(自身)->str:
        '这一行说的是新会话的默认，不是当前会话'
        return '启用完全权限后，新会话将减少确认步骤，并且可以直接执行更多操作，包括敏感操作、文件修改或外部命令。仅建议在你信任后续任务时使用。'

    def 处于确认禁用(自身)->bool:
        '不可写或正在保存时不能确认'
        状态=自身.本轮状态
        if 状态 is None:
            return True
        return 状态.可写 is not True or 状态.状态=='saving'

    def 菜单摆放(自身)->菜单方位:
        '贴在行右侧，右对齐'
        return 菜单方位(弹出侧='bottom',对齐='end')

    def 提交选定(自身,标识:str):
        '把默认档写回设置。写入结果由控制器自己的快照收敛'
        选定=自身.份额.选定
        if 选定 is not None:
            选定(标识)

    def 新建触发钮(自身)->object:
        '触发钮：一段当前标签与下折箭头'
        return 默认权限触发按钮(自身)

    def 读当前标签(自身)->str:
        '有当前档用产品标签。没有时按忙碌与否给加载中或不可用'
        状态=自身.本轮状态
        选中项=None if 状态 is None else 状态.选中项()
        if 选中项 is not None:
            return 选中项.标签
        if 自身.处于忙碌() is True:
            return '加载中'
        return '不可用'

    def 渲染(自身)->object:
        '标题、说明与触发钮。开着时交出菜单'
        自身.重读状态()
        if 自身.可用() is not True:
            return span({'style':'display:contents'})
        状态=自身.本轮状态
        说明属性={'class':'desc','data-dsh-css':行样式模块}
        if 状态.错误 is not None:
            说明属性['role']='alert'
            描述=状态.错误
        else:
            描述=自身.说明文字
        列=[
            div({'class':'rowText','data-dsh-css':行样式模块},
                div({'class':'title','data-dsh-css':行样式模块},'权限'),
                div(说明属性,描述)),
            *自身.装层(),
        ]
        return div({'class':'row','data-dsh-css':行样式模块},*列)

@数据类(frozen=True)
class 权限切换按钮份额:
    '这一颗按钮要读的目录、会话与动作。锁定为真时整颗不可按'
    目录:object
    会话面:object
    会话标识:object
    选择:object|None=None
    锁定:bool=False


class 权限切换触发按钮(button):
    '撰写器上的权限触发钮：图标、当前档标签与下折箭头'
    def __init__(自身,页面:权限切换按钮):
        当前值=页面.读显示值()
        条目=None
        if 页面.本轮目录 is not None:
            条目=页面.本轮目录.查找(当前值)
        标签=页面.读当前标签()
        图标=预设选择面工具.新建档位图标(当前值)
        属性={
            'type':'button',
            'class':'trigger',
            'data-dsh-css':按钮样式模块,
            'aria-haspopup':'menu',
            'aria-expanded':'true' if 页面.打开 else 'false',
            'aria-label':'访问模式，当前：'+标签,
            '被点击时':页面.点击_触发按钮,
        }
        if 页面.处于忙碌() is True or 页面.处于禁用() is True:
            属性['disabled']=True
        if 当前值==自动审查预设:
            说明='无沙箱运行；每次原生工具调用和 PTC 内层调用前由同一模型进行实验性审查。'
        else:
            说明=None if 条目 is None else 条目.说明
        if 说明 is not None:
            属性['title']=说明
        图标格子=[] if 图标 is None else [图标]
        super().__init__(属性,
            span({'class':'triggerIcon','data-dsh-css':按钮样式模块,
                'aria-hidden':'true'},*图标格子),
            span({'class':'triggerLabel','data-dsh-css':按钮样式模块},标签),
            span({'class':'chevron chevronOpen' if 页面.打开 else 'chevron',
                'data-dsh-css':按钮样式模块,'aria-hidden':'true'},
                描边图标集.下箭头({})),
        )


class 权限切换按钮(预设选择面):
    '撰写器上的当前会话权限。没有投影或没有目录时整颗不占画面'
    __样式表__=权限切换按钮样式表
    必需份额=('目录','会话面','会话标识')
    __监听事件__=(目录变了,目录失效了,会话投影变了)

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '多记本轮目录与投影'
        super().__init__(属性,**关键字参数)
        自身.份额=预设选择面工具.读权限切换按钮份额(自身.属性)
        自身.本轮目录=None
        自身.本轮当前值=None

    def 重读状态(自身):
        '读一次目录与投影，把不再成立的开合与确认收掉'
        自身.份额=预设选择面工具.读权限切换按钮份额(自身.属性)
        自身.本轮目录=自身.份额.目录.读快照()
        自身.本轮当前值=预设选择面工具.读会话权限当前值(自身.份额.会话面,自身.份额.会话标识)
        if 自身.本轮目录 is None or 自身.本轮当前值 is None:
            自身.打开=False
            自身.已认=False
            自身.确认预设=None
            return
        if 自身.确认预设 is not None and 自身.本轮目录.查找(自身.确认预设) is None:
            自身.已认=False
            自身.确认预设=None

    def 可用(自身)->bool:
        '没有目录或没有投影时整颗不占画面'
        return 自身.本轮目录 is not None and 自身.本轮当前值 is not None

    def 读当前值(自身)->str|None:
        '这场会话的权限投影当前值'
        return 自身.本轮当前值

    def 计算档条目(自身)->list:
        '目录里的每一档。自动审查在标签后缀实验徽标，行前缀是各自的图标'
        条目表=[]
        for 项 in 自身.本轮目录.选项:
            标签=呈现工具.展示档位标签(项.标识,项.名称)
            if 项.标识==自动审查预设:
                标签=标签+' EXP'
            条目={'id':项.标识,'label':标签}
            图标=预设选择面工具.新建档位图标(项.标识)
            if 图标 is not None:
                条目['icon']=图标
            条目表.append(条目)
        return 条目表

    def 处于禁用(自身)->bool:
        '份额说锁定时不可按'
        return 自身.份额.锁定 is True

    def 需要确认(自身,标识:str)->bool:
        '完全权限与自动审查都要过风险确认'
        return 标识==完全权限预设 or 标识==自动审查预设

    def 读确认说明(自身)->str:
        '当前会话的档，影响的是正在跑的这场'
        return '启用完全权限后，智能体将减少确认步骤，并且可以直接执行更多操作，包括敏感操作、文件修改或外部命令。仅建议在你信任当前任务时使用。'

    def 处于确认禁用(自身)->bool:
        '锁定时连确认也不能按'
        return 自身.份额.锁定 is True

    def 菜单摆放(自身)->菜单方位:
        '贴在撰写器上方，左对齐'
        return 菜单方位(弹出侧='top',对齐='start')

    def 提交选定(自身,标识:str):
        '经 /permission 命令切换当前会话。结果由会话投影收敛'
        选定=自身.份额.选择
        if 选定 is not None:
            选定(标识)

    def 读当前标签(自身)->str:
        '当前档的产品标签'
        当前值=自身.读显示值()
        条目=自身.本轮目录.查找(当前值) if 自身.本轮目录 is not None else None
        return 呈现工具.展示档位标签(当前值,当前值 if 条目 is None else 条目.名称)

    def 新建触发钮(自身)->object:
        '触发钮：图标、当前档标签与下折箭头'
        return 权限切换触发按钮(自身)

    def 渲染(自身)->object:
        '只有触发钮或菜单，确认框按需接在后面'
        自身.重读状态()
        if 自身.可用() is not True:
            return span({'style':'display:contents'})
        return span({'style':'display:contents'},*自身.装层())
