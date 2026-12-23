'进程权限目录供两个界面面共用。默认行写新建会话的设置，切换按钮改当前这场会话'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from . import 呈现
from . import 异常
from . import 目录
from . import 默认权限设置
from . import 预设选择面
from . import 样式_默认权限行
from . import 样式_权限切换按钮
from .异常 import 权限预设错误
from .预设选择面 import 读会话权限当前值,默认权限行,权限切换按钮
from .默认权限设置 import 权限预设设置控制器
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .目录 import 权限预设目录

__all__=[
    '呈现','异常','目录','默认权限设置','预设选择面',
    '样式_默认权限行','样式_权限切换按钮',
    '默认权限行','权限切换按钮',
    '取会话标识','提交权限切换','新建装饰','登记界面','权限预设界面插件','权限预设错误',
]

#settings 是可选的：缺席时默认权限行标不可用，本包照样激活


def 取会话标识(会话上下文:object)->object:
    '命令壳传来的会话身份。输入触发给的是带 sessionId 的字典，其余是对象'
    if isinstance(会话上下文,dict):
        return 会话上下文['sessionId']
    return 会话上下文.sessionId


def 提交权限切换(命令面:object,会话标识:object,预设:str)->bool:
    '经 /permission 命令切换当前会话。宿主拒绝时抛给调用方'
    结局=命令面.执行({'sessionId':会话标识},'/permission '+预设)
    if 结局['kind']!='success':
        文本=结局.get('text')
        raise 权限预设错误('权限切换失败：'+('未知原因' if 文本 is None else 文本))
    return True


def 新建装饰(命令面:object,会话面:object,进程目录:权限预设目录)->object:
    '/permission 的裸调用装饰：选项读进程目录，选中提交同一条命令'
    # 没有权限投影就不提供这条命令的弹出
    def 有权限投影(会话上下文:object)->bool:
        '当前会话有权限投影才装饰这条命令'
        绑定=会话面.binding(取会话标识(会话上下文))
        if 绑定 is None:
            return False
        return 绑定.session.projections.面('permissions').取快照() is not None

    def 读当前值(会话上下文:object)->str:
        '当前会话的权限投影当前值。没有就抛，由弹出壳显示失败'
        当前值=读会话权限当前值(会话面,取会话标识(会话上下文))
        if 当前值 is None:
            raise 权限预设错误('当前会话读不到权限投影')
        return 当前值

    # 候选和选中都在弹出时现读这场会话
    def 弹出选项(会话上下文:object,信号:object)->list:
        '弹出里的候选。当前档打上选中，需要风险门的档带上确认文案'
        # 选项表按目录顺序现读
        当前值=读当前值(会话上下文)
        目录值=进程目录.加载()
        选项表=[]
        for 项 in 目录值.选项:
            条目={
                'id':项.标识,
                'label':呈现.展示档位标签(项.标识,项.名称),
            }
            if 项.标识==呈现.自动审查预设:
                条目['badge']='EXP'
                条目['detail']='无沙箱运行；每次原生工具调用和 PTC 内层调用前由同一模型进行实验性审查。'
            elif 项.说明 is not None:
                条目['detail']=项.说明
            if 项.标识==当前值:
                条目['active']=True
            if 项.标识==呈现.自动审查预设:
                条目['confirmation']={
                    'title':'确认启用自动审查（实验）？',
                    'description':'自动审查不使用沙箱。每次原生工具调用和 PTC 内层调用前，都会由与当前 agent 相同的模型进行审查；审查拒绝的调用由你批准或拒绝。此功能仍属实验性，可能误放行或误拒绝，并会消耗额外 token。',
                    'acknowledgeLabel':'我已了解这些风险，并愿意继续',
                    'cancelLabel':'取消',
                    'confirmLabel':'启用自动审查',
                }
            elif 项.标识==呈现.完全权限预设:
                条目['confirmation']={
                    'title':'确认启用完全权限？',
                    'description':'启用完全权限后，智能体将减少确认步骤，并且可以直接执行更多操作，包括敏感操作、文件修改或外部命令。仅建议在你信任当前任务时使用。',
                    'acknowledgeLabel':'我已了解风险，并愿意继续',
                    'cancelLabel':'取消',
                    'confirmLabel':'启用完全权限',
                }
            选项表.append(条目)
        return 选项表

    def 弹出选中(选项项:dict,会话上下文:object):
        '提交切换。弹出壳只认成功与否，不读返回值'
        提交权限切换(命令面,取会话标识(会话上下文),选项项['id'])
        return None

    return 命令面.decorate({
        'name':'permission',
        'available':有权限投影,
        'ui':{'kind':'popupSelect','options':弹出选项,'onSelect':弹出选中},
    })


def 登记界面(上下文:上下文,命令面:object,会话面:object,进程目录:权限预设目录):
    '登记进程权限目录、默认权限行与权限切换按钮三样'
    # 控制器和目录的拆除登记在副作用上
    控制器=权限预设设置控制器(上下文,进程目录)

    def 装控制器()->可调用:
        '默认权限行控制器跟着插件走'
        def 拆控制器():
            '停止跟随设置与目录'
            控制器.拆除()
        return 拆控制器

    def 装目录()->可调用:
        '进程权限目录跟着插件走'
        def 拆目录():
            '停止订阅，之后的目录变化不再进来'
            进程目录.拆除()
        return 拆目录

    # 默认行要控制器，按钮要这场会话的提交
    def 行注入(*位置参数:object)->dict:
        '默认权限行要的控制器与两个动作'
        return {
            '控制器':控制器,
            '加载':控制器.加载,
            '选定':控制器.选定,
        }

    def 按钮注入(会话标识:object,*位置参数:object)->dict:
        '权限切换按钮要的目录、会话面与提交动作'
        def 选定(预设:str)->bool:
            '经 /permission 命令切换当前会话'
            return 提交权限切换(命令面,会话标识,预设)
        return {
            '目录':进程目录,
            '会话面':会话面,
            '会话标识':会话标识,
            'select':选定,
        }

    # 等槽出现再登记，目录作废时收起已经打开的弹出
    def 登记设置行()->object:
        '等通用设置条目槽出现再登记默认权限行'
        return 上下文.slots.register({
            'name':'settings.general.item',
            'id':'permission',
            'order':-20,
            'inject':行注入,
        },预设选择面.默认权限行)

    def 登记切换按钮()->object:
        '撰写器上的权限切换按钮'
        return 上下文.slots.register({
            'name':'conversation.input.permission',
            'inject':按钮注入,
        },预设选择面.权限切换按钮)

    def 收起过期弹出(*位置参数:object):
        '旧目录作废时收起已经打开的 /permission 弹出，草稿留着'
        命令面.dismiss('permission')

    上下文.副作用(装控制器,'ui-permission: 默认权限行控制器')
    上下文.副作用(装目录,'ui-permission: 进程权限目录')
    上下文.slots.inject('settings.general.item',登记设置行)
    上下文.slots.inject('conversation.input.permission',登记切换按钮)
    上下文.监听(目录.目录失效了,收起过期弹出)
    新建装饰(命令面,会话面,进程目录)


class 权限预设界面插件:
    '登记 /permission 弹出、新会话默认权限行，以及撰写器上的权限切换按钮'
    依赖=['commandUi','sessions','slots','permissionPresets','configForms']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置。此时不登记任何东西'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '建进程权限目录，再把三处界面面挂上'
        上下文=自身.上下文
        进程目录=目录.权限预设目录(上下文)
        登记界面(上下文,上下文.commandUi,上下文.sessions,进程目录)


default=权限预设界面插件
