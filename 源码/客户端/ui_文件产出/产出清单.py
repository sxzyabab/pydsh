'收口回合上的改动卡和已声明文件'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,span
lazy from ..ui_基础界面组件 import 描边图标集
lazy from ..ui_基础界面组件 import 组件
lazy from .改动 import 审阅坐标,读改动摘要,改动摘要网址,改动对比网址
lazy from .已呈现 import 已呈现文件网址
lazy from .已呈现文件卡 import 新建已呈现文件卡
lazy from .文件动作 import 槽名产出文件动作
lazy from .改动文件 import 改动对比坐标,改动卡,改动文件规格,读改动文件规格,上箭头
lazy from .回合产出 import 收口改动,收口已呈现
lazy from .审阅存储 import 变化事件
lazy from ..ui_设置 import 设置解析值变了,设置文档变了,设置命名空间变了
lazy from .样式_产出清单 import 样式模块,所有样式

__all__=[
    '选出交付物','交付物','清单开关','产出清单','样式模块','所有样式',
]

折叠已呈现上限=4
会话列表变了='session/list-changed'#会话列表源换值后广播


@数据类(frozen=True)
class 交付物:
    '''一轮的交付。
    改动是 workspace/changes 宣告，已呈现是文件声明表，
    两者都没有时整份缺席。'''
    改动:object
    已呈现:tuple


@数据类(frozen=True)
class 清单开关:
    '一条回合尾的展开状态，同一会话同一序号共用一份'
    展开:bool=False
    改动展开:bool=False


@数据类(frozen=True)
class 产出清单规格:
    '''回合尾交付清单的只读形状。
    改动为 None 时不画改动卡，
    已呈现为空时不画文件段，
    宿主是 error 表示桌面信息读不到，None 表示还没读到，
    可折表示已呈现超过折叠上限，可见是这一轮真正画出来的文件。'''
    会话标识:object
    序号:object
    目录:str|None
    改动:object
    已呈现:tuple
    可见:tuple
    打开态:dict
    宿主:object
    可折:bool
    展开:bool
    改动展开:bool
    打开文件:object
    打开审阅:object
    打开已呈现:object
    读取对比:object
    重读宿主:object
    渲染槽:object
    对比:object


def 选出交付物(所有者:dict)->交付物|None:
    '有改动宣告或已声明文件才出现'
    改动=收口改动(所有者)
    已呈现=收口已呈现(所有者)
    if 改动 is None and len(已呈现)==0:
        return None
    return 交付物(改动=改动,已呈现=tuple(已呈现))


class 产出清单(组件):
    '''改动卡，以及已声明文件和它们的打开状态。
    展开状态按会话与序号留在实例上，同一轮重建也还在。'''
    __样式表__=所有样式
    必需份额=('sessionId','seq','开发者工具偏好','对比','打开器','摘要','会话面')
    __监听事件__=(
        变化事件,会话列表变了,设置解析值变了,设置文档变了,设置命名空间变了,
    )

    def __init__(自身,属性:dict):
        '展开状态按会话与序号留着'
        super().__init__(属性)
        自身.开关表={}
        自身.规格=None

    def 状态键(自身)->str:
        '同一会话同一序号共用一份展开状态'
        return str(自身.属性['sessionId'])+':'+str(自身.属性['seq'])

    def 取开关(自身)->清单开关:
        '这一序号的展开状态，没有就种一份'
        键=自身.状态键()
        if 键 not in 自身.开关表:
            自身.开关表[键]=清单开关()
        return 自身.开关表[键]

    def 读规格(自身)->产出清单规格|None:
        '把钩子、交付物与展开状态读成一份规格'
        交付=选出交付物(自身.属性)
        if 交付 is None:
            自身.开关表.pop(自身.状态键(),None)
            return None
        开关=自身.取开关()
        显示差异=自身.属性['开发者工具偏好'].已启用() is True
        目录=自身.读目录()
        打开态=自身.读打开态()
        宿主=自身.读宿主()
        摘要=None
        改动=None
        会话标识=自身.属性['sessionId']
        if 显示差异 is True and 交付.改动 is not None:
            宣告=交付.改动
            摘要=自身.读摘要(宣告['seq'])
            if 摘要 is None:
                读=自身.取回调('loadChangesSummary')
                if callable(读):
                    读(会话标识,宣告['seq'])
                    摘要=自身.读摘要(宣告['seq'])
            if type(摘要) is dict and 'files' in 摘要:
                if type(摘要['files']) is list and len(摘要['files'])>0:
                    if 读改动摘要(摘要) is not None:
                        改动={'seq':宣告['seq'],**摘要}
        if 宿主 is None:
            重读=自身.取回调('reloadPresentedHost')
            if callable(重读):
                重读()
                宿主=自身.读宿主()
        已呈现=交付.已呈现
        可折=len(已呈现)>折叠已呈现上限
        可见=已呈现
        if 可折 is True and 开关.展开 is not True:
            可见=已呈现[:折叠已呈现上限]
        return 产出清单规格(
            会话标识=会话标识,
            序号=自身.属性['seq'],
            目录=目录,
            改动=改动,
            已呈现=已呈现,
            可见=可见,
            打开态=打开态,
            宿主=宿主,
            可折=可折,
            展开=开关.展开,
            改动展开=开关.改动展开,
            打开文件=自身.取回调('openFile'),
            打开审阅=自身.取回调('openChangesReview'),
            打开已呈现=自身.取回调('openPresented'),
            读取对比=自身.取回调('loadChangesDiff'),
            重读宿主=自身.取回调('reloadPresentedHost'),
            渲染槽=自身.取回调('renderSlot'),
            对比=自身.属性['对比'],
        )

    def 取回调(自身,名称:str)->object:
        '份额里的回调，缺席为 None'
        if 名称 in 自身.属性:
            return 自身.属性[名称]
        return None

    def 读目录(自身)->str|None:
        '这一会话的 cwd'
        会话标识=自身.属性['sessionId']
        按号=自身.属性['会话面'].list.取快照()['byId']
        if 会话标识 not in 按号:
            return None
        return 按号[会话标识].get('cwd')

    def 读打开态(自身)->dict:
        '按文件动作地址的打开阶段'
        return 自身.属性['打开器'].读快照().按址

    def 读宿主(自身)->object:
        '桌面元数据，读不到时是 error'
        return 自身.属性['打开器'].读宿主快照().桌面元数据

    def 读摘要(自身,序号:object)->object:
        '这一宣告的摘要'
        快照=自身.属性['摘要'].读快照()
        网址=改动摘要网址(自身.属性['sessionId'],序号)
        return 快照.按址.get(网址)

    def 渲染(自身)->object:
        '改动卡与交付文件段'
        自身.规格=自身.读规格()
        规格=自身.规格
        if 规格 is None:
            return div({
                'data-dsh-css':样式模块,
                'class':'root',
                'data-empty':'true',
            })
        根属性={'data-dsh-css':样式模块,'class':'root'}
        if 规格.改动 is not None:
            根属性['data-after-changes']='true'
        子=[]
        if 规格.改动 is not None:
            子.append(自身.计算改动卡(规格))
        if len(规格.已呈现)>0:
            子.append(自身.计算文件段(规格))
        return div(根属性,*子)

    def 计算改动卡(自身,规格:产出清单规格)->object:
        '改动卡整棵描述。对比缺的在这里各请一次'
        属性={
            'changes':规格.改动,
            'cwd':规格.目录,
            'sessionId':规格.会话标识,
            '对比':规格.对比,
            'loadChangesDiff':规格.读取对比,
            '展开':规格.改动展开,
            '切换展开':自身.切换改动展开,
            'openReview':自身.计算打开审阅(规格),
        }
        卡规格=读改动文件规格(属性)
        if 卡规格 is not None and callable(规格.读取对比):
            自身.确保对比(卡规格,规格.读取对比)
        return 改动卡(属性)

    def 确保对比(自身,卡规格:改动文件规格,读:可调用):
        '预览里缺的对比各请一次。到了由 变化事件 带回刷新'
        if 卡规格.会话标识 is None or 卡规格.序号 is None:
            return
        for 下标 in 改动对比坐标(卡规格):
            网址=改动对比网址(卡规格.会话标识,卡规格.序号,下标)
            if 网址 in 卡规格.对比.读快照().按址:
                continue
            读(卡规格.会话标识,卡规格.序号,下标)

    def 计算打开审阅(自身,规格:产出清单规格)->可调用:
        '落到这一轮的某个文件'
        坐标=审阅坐标(
            会话标识=规格.会话标识,
            序号=规格.改动['seq'],
            回合号=规格.改动['turn'],
        )

        def 打开审阅(下标:object):
            '交给右栏'
            回调=规格.打开审阅
            if callable(回调):
                回调(坐标,下标)
        return 打开审阅

    def 计算文件段(自身,规格:产出清单规格)->object:
        '主机状态、交付文件行与折叠钮'
        盒=[]
        if 规格.宿主=='error':
            盒.append(div({
                'data-dsh-css':样式模块,
                'class':'hostStatus',
            },span({},'无法读取主机桌面信息'),
                button({
                    'data-dsh-css':样式模块,
                    'class':'retry',
                    'type':'button',
                    '被点击时':自身.点击_重读按钮,
                },'重试')))
        elif type(规格.宿主) is dict:
            可用='available' in 规格.宿主 and 规格.宿主['available'] is True
            if 可用 is not True:
                盒.append(span({
                    'data-dsh-css':样式模块,
                    'class':'hostStatus',
                },'此主机没有可用的桌面，无法使用外部程序打开文件或文件夹；'
                    '文件仍可在侧边栏预览'))
        行子=[]
        for 文件 in 规格.可见:
            卡=自身.计算文件卡(规格,文件)
            if 卡 is not None:
                行子.append(卡)
        行属性={
            'data-dsh-css':样式模块,
            'class':'presented',
            'data-presented-files-row':'',
        }
        if len(规格.已呈现)==1:
            行属性['data-single']='true'
        盒.append(div(行属性,*行子))
        if 规格.可折 is True:
            盒.append(自身.计算展开钮(规格))
        return div({'data-dsh-css':样式模块,'class':'root'},*盒)

    def 计算文件卡(自身,规格:产出清单规格,文件:dict)->object:
        '一份交付文件。动作槽与侧栏预览都按这一份的坐标'
        网址=已呈现文件网址(规格.会话标识,文件['seq'],文件['index'])
        阶段=None
        if 网址 in 规格.打开态:
            阶段=规格.打开态[网址]
        可用=False
        if type(规格.宿主) is dict:
            可用='available' in 规格.宿主 and 规格.宿主['available'] is True

        def 做动作(动作名:object,应用:object=None)->object:
            '打开或揭示这一份'
            打开=规格.打开已呈现
            if callable(打开):
                return 打开(规格.会话标识,文件['seq'],
                    文件['index'],动作名,应用)
            return None

        def 预览():
            '侧栏打开这个路径'
            打开=规格.打开文件
            if callable(打开):
                打开(文件['path'])

        动作=None
        if callable(规格.渲染槽):
            动作=规格.渲染槽(槽名产出文件动作,{
                'actionUrl':网址,
                'available':可用,
                'pending':阶段=='opening' or 阶段=='revealing',
                'onAction':做动作,
            })
        return 新建已呈现文件卡({
            'file':文件,
            'cwd':规格.目录,
            'phase':阶段,
            'host':None if 规格.宿主=='error' else 规格.宿主,
            'onPreview':预览,
            '动作':动作,
        })

    def 计算展开钮(自身,规格:产出清单规格)->object:
        '交付文件列表的展开或收起'
        总数=len(规格.已呈现)
        if 规格.展开 is True:
            折文='收起'
            折标='收起交付文件列表'
            折图标=上箭头()
        else:
            折文='全部 '+str(总数)+' 个文件'
            折标='展开全部 '+str(总数)+' 个交付文件'
            折图标=描边图标集.下箭头({})
        return button({
            'data-dsh-css':样式模块,
            'class':'toggle',
            'type':'button',
            'aria-expanded':'true' if 规格.展开 else 'false',
            'aria-label':折标,
            '被点击时':自身.切换展开,
        },span({},折文),折图标)

    def 点击_重读按钮(自身,事件:object=None):
        '再读桌面信息'
        重读=None
        if 自身.规格 is not None:
            重读=自身.规格.重读宿主
        if callable(重读):
            重读()

    def 切换展开(自身,事件:object=None):
        '交付文件列表展开或收起'
        键=自身.状态键()
        开关=自身.取开关()
        自身.开关表[键]=清单开关(
            展开=开关.展开 is not True,
            改动展开=开关.改动展开,
        )
        自身.刷新()

    def 切换改动展开(自身,事件:object=None):
        '改动卡的文件列表展开或收起'
        键=自身.状态键()
        开关=自身.取开关()
        自身.开关表[键]=清单开关(
            展开=开关.展开,
            改动展开=开关.改动展开 is not True,
        )
        自身.刷新()
