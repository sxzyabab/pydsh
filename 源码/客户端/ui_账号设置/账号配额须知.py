'账号余额用尽时接管全帧额度通知'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import span,元素
lazy from ..ui_基础界面组件 import 按钮
lazy from ..ui_基础界面组件 import 模态
lazy from ..ui_基础界面组件 import 吐司
lazy from ..ui_基础界面组件 import 具名图标
lazy from ..ui_基础界面组件 import 组件
lazy from .登记环境 import 账号变了
lazy from .平台页 import 平台页变了

__all__=['账号配额须知','账号配额须知规格','账号配额须知规格工具']

额度说明='没有可用额度时，DeepSeek Harness 无法开始新的任务，是否前往充值？或者可以稍后前往 设置 → 账号与余额 进行充值。'


@数据类(frozen=True)
class 账号配额须知规格:
    '''额度通知这一轮的只读形状。
    matched 缺席或不是 dict 时通知为空，消息也因此是空串；
    message 缺席或为 None 时是空串；
    账号状态取自 账号操作 里账号快照的 view.status，快照缺席时按 None；
    账号失败取自同一快照的 failed，缺席或为假都按 False；
    平台页取自 账号操作 里平台页的快照，缺席按 None；
    openPlatformPage 缺席或不可调用时不能打开充值页；
    dismiss、keepOpen 缺席或不可调用时没有对应动作。
    '''
    消息:str=''
    账号状态:object=None
    账号失败:bool=False
    平台页:object=None
    打开平台页:object=None
    关闭回调:object=None
    占住回调:object=None


class 账号配额须知规格工具:
    '账号配额须知份额的读取'

    @staticmethod
    def 读账号配额须知规格(属性:dict)->账号配额须知规格:
        '外部份额只在这里读一次，渲染只读字段'
        通知=属性['matched'] if 'matched' in 属性 else None
        if type(通知) is not dict:
            通知=None
        消息=''
        关闭=None
        占住=None
        if 通知 is not None:
            原始=通知['message'] if 'message' in 通知 else None
            if 原始 is not None:
                消息=str(原始)
            关闭=通知['dismiss'] if 'dismiss' in 通知 else None
            占住=通知['keepOpen'] if 'keepOpen' in 通知 else None
        if 关闭 == None or not callable(关闭):
            关闭=None
        if 占住 == None or not callable(占住):
            占住=None
        #账号视图的 status 和平台页一起交给卡片
        账号状态=None
        账号失败=False
        操作=属性['账号操作']
        读账号=操作.读账号
        if 读账号 != None and callable(读账号):
            快照=读账号()
            if type(快照) is dict:
                视图=快照.get('view')
                if type(视图) is dict:
                    账号状态=视图.get('status')
                账号失败=bool(快照.get('failed'))
        平台页=None
        读平台页=操作.读平台页
        if 读平台页 != None and callable(读平台页):
            平台页=读平台页()
        打开=属性.get('openPlatformPage')
        if 打开 == None or not callable(打开):
            打开=None
        return 账号配额须知规格(
            消息=消息,
            账号状态=账号状态,
            账号失败=账号失败,
            平台页=平台页,
            打开平台页=打开,
            关闭回调=关闭,
            占住回调=占住,
        )


class 账号配额须知(组件):
    '已登录且有原生页时出充值对话框。否则用原来的提示'
    必需份额=('matched','账号操作')
    __监听事件__=(账号变了,平台页变了)

    def __init__(自身,属性:dict):
        '提示条与对话框的开合和占用留在实例上'
        super().__init__(属性)
        自身.已打开=False
        自身.先前已登录=None
        自身.放开占住=None
        自身.放开页面=None
        自身.本轮坑名=None

    def 读本轮(自身)->tuple:
        '这一轮该出吐司、对话框还是都不出。读里有副作用，一次渲染只走一遍'
        规格=账号配额须知规格工具.读账号配额须知规格(自身.属性)
        已登录=规格.账号状态=='credential-stored'
        if 自身.先前已登录 and not 已登录:
            自身.放开()
            自身.关通知()
        自身.先前已登录=已登录
        if (规格.账号状态 is None and not 规格.账号失败
                and 规格.打开平台页 is not None):
            return 规格,'无'
        if not 已登录 or 规格.打开平台页 is None:
            return 规格,'吐司'
        if 自身.已打开 or 规格.平台页 is not None:
            return 规格,'无'
        return 规格,'模态'

    def 子组件(自身)->tuple:
        '吐司或充值对话框，二选一。两者都不听事件，标识带这一轮的内容签名'
        规格,形=自身.读本轮()
        自身.本轮坑名=None
        if 形=='吐司':
            自身.本轮坑名='吐司'+规格.消息
            return ((自身.本轮坑名,吐司,{
                'text':规格.消息,
                'icon':具名图标.警告16({'size':18}),
                'onDone':自身.点击_取消按钮,
            }),)
        if 形=='模态':
            自身.本轮坑名='模态'+str((自身.已打开,str(规格.平台页)))
            return ((自身.本轮坑名,模态,{
                'open':True,
                'title':'当前无可用余额',
                'closeLabel':'关闭',
                'description':额度说明,
                'onClose':自身.点击_取消按钮,
                'footer':[
                    按钮(子节点='取消',变体='outline',按下=自身.点击_取消按钮),
                    按钮(子节点='去充值',变体='primary',按下=自身.点击_充值按钮),
                ],
            }),)
        return ()

    def 渲染(自身)->元素|None:
        '吐司与对话框都是子组件，宿主把这一轮的坑交出去'
        if 自身.本轮坑名 is None:
            return span({'style':'display:contents'})
        坑=自身.取坑(自身.本轮坑名)
        if 坑 is None:
            return span({'style':'display:contents'})
        return 坑

    def 放开(自身):
        '同时放下页面请求和通知占住'
        if 自身.放开页面 is not None:
            自身.放开页面()
            自身.放开页面=None
        if 自身.放开占住 is not None:
            自身.放开占住()
            自身.放开占住=None

    def 关通知(自身):
        '通知自己收下这次关闭'
        规格=账号配额须知规格工具.读账号配额须知规格(自身.属性)
        if 规格.关闭回调 is not None:
            规格.关闭回调()

    def 点击_取消按钮(自身,_事件:object=None):
        '关掉额度通知'
        自身.关通知()

    def 点击_充值按钮(自身,_事件:object=None):
        '先占住通知，再打开充值页。返回后关闭通知'
        规格=账号配额须知规格工具.读账号配额须知规格(自身.属性)
        if 规格.占住回调 is not None and 自身.放开占住 is None:
            自身.放开占住=规格.占住回调()
        if 规格.打开平台页 is None:
            return

        def 返回(_原因:object=None):
            '充值页结束'
            自身.放开页面=None
            自身.关通知()

        自身.放开页面=规格.打开平台页('top-up',返回)
        自身.已打开=True
        自身.刷新()

    def 拆除(自身):
        '卸下时不能留下占住或页面请求'
        自身.放开()
        super().拆除()
