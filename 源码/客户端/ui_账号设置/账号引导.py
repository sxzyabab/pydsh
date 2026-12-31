'模型凭据引导里的账号登录'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import span,元素
lazy from ..ui_基础界面组件 import 组件
lazy from .登记环境 import 账号变了,主题变了
lazy from .登录对话框 import 登录对话框
lazy from .样式_登录对话框 import 所有样式

__all__=['账号引导','账号引导规格','账号引导规格工具','所有样式']


@数据类(frozen=True)
class 账号引导规格:
    '''账号引导的只读形状。
    账号操作里的快照缺席时按空字典，主题缺席时按浅色。
    setOnboarding 缺席时就不声明引导占用。
    complete、start、cancel、改用密钥、showLogin 缺席就不响应。
    '''
    取账号:可调用|None=None
    取主题:可调用|None=None
    设引导:可调用|None=None
    完成:可调用|None=None
    开始:可调用|None=None
    取消:可调用|None=None
    显示登录:可调用|None=None
    用密钥:可调用|None=None


class 账号引导规格工具:
    '账号引导份额的读取'

    @staticmethod
    def 读账号引导规格(属性:dict)->账号引导规格:
        '外部份额只在这里读一次，渲染只读字段'
        if type(属性) is not dict:
            raise TypeError('账号引导份额必须是 dict')
        操作=属性['账号操作']
        return 账号引导规格(
            取账号=操作.读账号,
            取主题=属性['主题'].取主题,
            设引导=操作.get('setOnboarding'),
            完成=属性.get('complete'),
            开始=操作.开始,
            取消=属性.get('cancel'),
            显示登录=操作.get('showLogin'),
            用密钥=属性.get('改用密钥'),
        )


class 账号引导(组件):
    '未登录时显示登录框。登录成功就完成引导'
    __样式表__=所有样式
    必需份额=('账号操作','主题')
    __监听事件__=(账号变了,主题变了)

    def __init__(自身,属性:dict):
        '只留引导声明、完成上报与这一轮的框材料'
        super().__init__(属性)
        自身.已声明=False
        自身.已报告=False
        自身.框材料=None

    def 读色板(自身,规格:账号引导规格)->str:
        '主题里的色板。缺席按浅色'
        if 规格.取主题 is None:
            return 'light'
        快照=规格.取主题()
        活动=快照.get('active') if isinstance(快照,dict) else None
        if not isinstance(活动,dict):
            return 'light'
        色板=活动.get('colorScheme')
        if 色板 in ('light','dark'):
            return 色板
        return 'light'

    def 读本轮(自身)->dict|None:
        '声明一次引导占用，再按账号快照算这一轮的框材料；不要框时是 None'
        规格=账号引导规格工具.读账号引导规格(自身.属性)
        if not 自身.已声明:
            if 规格.设引导 is not None:
                规格.设引导(True)
            自身.已声明=True
        读=规格.取账号
        if 读 is None:
            账号={}
        else:
            值=读()
            if type(值) is not dict:
                账号={}
            else:
                账号=值
        视图=账号.get('view')
        if type(视图) is not dict:
            视图=None
        if 视图 is not None and 视图.get('status')=='credential-stored':
            if not 自身.已报告:
                if 规格.完成 is not None:
                    规格.完成()
                自身.已报告=True
            return None
        自身.已报告=False
        if 视图 is None:
            return None
        return {
            'account':账号,
            'colorScheme':自身.读色板(规格),
            'start':规格.开始,
            'cancel':规格.取消,
            'close':自身.关闭,
            '改用密钥':自身.改密钥,
        }

    def 子组件(自身)->tuple:
        '需要时挂一只登录对话框'
        自身.框材料=自身.读本轮()
        if 自身.框材料 is None:
            return ()
        return (('框',登录对话框,自身.框材料),)

    def 渲染(自身)->元素|None:
        '登录框是子组件，外壳只交出它的坑'
        if 自身.框材料 is None:
            return span({'style':'display:contents'})
        return 自身.取坑('框')

    def 关闭(自身):
        '关掉并完成引导'
        规格=账号引导规格工具.读账号引导规格(自身.属性)
        if 规格.显示登录 is not None:
            规格.显示登录(False)
        if 规格.完成 is not None:
            规格.完成()

    def 改密钥(自身):
        '改去填密钥'
        规格=账号引导规格工具.读账号引导规格(自身.属性)
        if 规格.显示登录 is not None:
            规格.显示登录(False)
        if 规格.用密钥 is not None:
            规格.用密钥()

    def 拆除(自身):
        '放开登录框的占有'
        规格=账号引导规格工具.读账号引导规格(自身.属性)
        if 自身.已声明 and 规格.设引导 is not None:
            规格.设引导(False)
        自身.已声明=False
        super().拆除()
