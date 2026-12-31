'设置里的账号页。只显示宿主给出的安全状态'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from decimal import Decimal
lazy from urllib.parse import urljoin as 拼接地址
lazy from pywebbridge.元素 import a,div,section,span,元素
lazy from ..ui_基础界面组件 import 按钮
lazy from ..ui_基础界面组件 import 具名图标
lazy from ..ui_基础界面组件 import 组件
lazy from .登记环境 import 账号变了,主题变了
lazy from .账号头像 import 账号头像工具
lazy from .授权网址 import 授权网址工具
lazy from .格式化余额 import 余额格式工具
lazy from .样式_账号头像 import 所有样式 as 头像样式表
lazy from .样式_账号分区 import 样式模块,所有样式 as 分区样式表

__all__=['账号分区','账号分区规格','账号分区规格工具','所有样式']

所有样式=list(分区样式表)+list(头像样式表)

进行中阶段=('initializing','waiting-browser','exchanging','committing')


class 余额行(div):
    '余额卡里的一行：标签加值。赠金行与更多链接行同形'
    def __init__(自身,*子:object):
        super().__init__({'data-dsh-css':样式模块,'class':'row'},*子)


class 余额分隔线(div):
    '余额卡里两行之间的分隔线'
    def __init__(自身):
        super().__init__({'data-dsh-css':样式模块,'class':'divider'})


@数据类(frozen=True)
class 账号分区规格:
    '''账号页这一轮的只读形状。
    账号操作里的快照缺席时按空字典；
    主题色板只认 light 与 dark，其余按 light；
    view 缺席时按没有视图，attempt.phase 决定活动与过期；
    details.profile.status 为 ready 且 value 是 dict 时才有资料；
    details.balance.status 为 ready 时才有钱包与赠金；
    头像只在已登录时读，status 缺席时是空串；
    start、openPlatformPage、avatarFailed 缺席或不可调用时没有对应动作。
    '''
    视图在:bool=False
    已登录:bool=False
    活动:bool=False
    是否忙碌:bool=False
    显示未登录:bool=True
    状态文:str=''
    未登录说明:str=''
    名字:str=''
    头像:object=None
    头像状态:object=None
    授权:object=None
    色板:str='light'
    余额列:tuple=()
    赠金列:tuple=()
    显示赠金:bool=False
    余额未知:bool=True
    链接用量:str=''
    链接充值:str=''
    开始:object=None
    打开平台页:object=None
    头像失败:object=None


class 账号分区规格工具:
    '账号分区份额的读取'

    @staticmethod
    def 读账号分区规格(属性:dict,忙:bool,失败了:bool)->账号分区规格:
        '外部份额只在这里读一次，渲染只读字段'
        操作=属性['账号操作']
        账号={}
        读账号=操作.读账号
        if 读账号 != None and callable(读账号):
            快照=读账号()
            if type(快照) is dict:
                账号=快照
        视图=账号.get('view')
        if type(视图) is not dict:
            视图=None
        细节=账号.get('details')
        if type(细节) is not dict:
            细节={}
        尝试=视图.get('attempt') if 视图 is not None else None
        if type(尝试) is not dict:
            尝试=None
        阶段=尝试.get('phase') if 尝试 is not None else None
        已登录=(视图 is not None
            and 视图.get('status')=='credential-stored')
        活动=阶段 in 进行中阶段
        账号失败=bool(账号.get('failed'))
        资料栏=细节.get('profile')
        if type(资料栏) is not dict:
            资料栏=None
        资料=None
        if (type(资料栏) is dict
                and 资料栏.get('status')=='ready'):
            候选=资料栏.get('value')
            if type(候选) is dict:
                资料=候选
        余额栏=细节.get('balance')
        if type(余额栏) is not dict:
            余额栏=None
        就绪=(余额栏 is not None
            and 余额栏.get('status')=='ready')
        钱包=None
        赠金钱包=[]
        if 就绪:
            候选=余额栏.get('value')
            if type(候选) is list:
                钱包=候选
            候赠=余额栏.get('bonusWallets')
            if type(候赠) is list:
                for 项 in 候赠:
                    if (type(项) is dict and 'balance' in 项
                            and Decimal(项['balance'])>0):
                        赠金钱包.append(项)
        余额列=[]
        if 钱包 is not None:
            for 项 in 钱包:
                符号='¥' if 项.get('currency')=='CNY' else '$'
                余额列.append(余额格式工具.格式化余额(项['balance'],符号))
        赠列=[]
        for 项 in 赠金钱包:
            符号='¥' if 项.get('currency')=='CNY' else '$'
            赠列.append(余额格式工具.格式化余额(项['balance'],符号))
        显示赠金=(not 就绪) or len(赠金钱包)>0
        #失败和过期优先。已登录时有联系方式就用它，资料没到就写加载中
        if 失败了 or 账号失败 or 阶段=='failed':
            状态文='操作未完成，请重试。'
        elif 阶段=='expired':
            状态文='登录已过期，请重试。'
        elif 活动:
            if 阶段=='initializing':
                状态文='正在发起登录…'
            elif 阶段=='waiting-browser':
                状态文='请在浏览器中继续'
            else:
                状态文='正在完成登录…'
        elif 已登录:
            if 资料 is not None and 资料.get('contact'):
                状态文=资料['contact']
            elif 资料栏 is None:
                状态文='加载中…'
            else:
                状态文='账号资料暂不可用'
        else:
            状态文='登录 DeepSeek 账号以开始使用'
        if 失败了 or 账号失败:
            未登录说明='操作未完成，请重试。'
        else:
            未登录说明='登录 DeepSeek Harness 账号获取专属 API Key'
        名字='已登录 DeepSeek'
        if 资料 is not None and 资料.get('name'):
            名字=资料['name']
        if not 已登录:
            名字='尚未登录'
        头像=账号.get('avatar')
        if type(头像) is not dict or not 已登录:
            头像=None
        头像状态=None
        if 头像 is not None:
            候选=头像.get('status','')
            头像状态='' if 候选 is None else str(候选)
        链接=视图.get('links') if 视图 is not None else None
        if type(链接) is not dict:
            链接={}
        链接用量=''
        if 链接.get('usageUrl'):
            链接用量=链接['usageUrl']
        链接充值=''
        if 链接.get('topUpUrl'):
            链接充值=链接['topUpUrl']
        授权=尝试.get('authorizeUrl') if 尝试 is not None else None
        色板='light'
        读主题=属性['主题'].取主题
        if 读主题 != None and callable(读主题):
            主题=读主题()
            活动色=主题.get('active') if type(主题) is dict else None
            if type(活动色) is dict:
                候选=活动色.get('colorScheme','light')
            else:
                候选='light'
            if 候选 in ('light','dark'):
                色板=候选
        开始=操作.开始
        if 开始 == None or not callable(开始):
            开始=None
        打开=getattr(操作,'打开平台页',None)
        if 打开 == None or not callable(打开):
            打开=None
        头像失败=getattr(操作,'头像失败',None)
        if 头像失败 == None or not callable(头像失败):
            头像失败=None
        return 账号分区规格(
            视图在=视图 is not None,
            已登录=已登录,
            活动=活动,
            是否忙碌=忙,
            显示未登录=not 已登录 and not 活动,
            状态文=状态文,
            未登录说明=未登录说明,
            名字=名字,
            头像=头像,
            头像状态=头像状态,
            授权=授权,
            色板=色板,
            余额列=tuple(余额列),
            赠金列=tuple(赠列),
            显示赠金=显示赠金,
            余额未知=余额栏 is None,
            链接用量=链接用量,
            链接充值=链接充值,
            开始=开始,
            打开平台页=打开,
            头像失败=头像失败,
        )


class 账号分区(组件):
    '资料、充值余额、赠金和平台链接'
    必需份额=('账号操作','主题')
    __样式表__=所有样式
    __监听事件__=(账号变了,主题变了)

    def __init__(自身,属性:dict):
        '记下忙、失败和平台页的放开器'
        super().__init__(属性)
        自身.忙=False
        自身.失败了=False
        自身.放开页面=None

    def 渲染(自身)->元素:
        '未登录且没有进行中的尝试时显示登录入口，否则显示分区'
        规格=账号分区规格工具.读账号分区规格(自身.属性,自身.忙,自身.失败了)
        if not 规格.已登录 and 自身.放开页面 is not None:
            自身.放开页面()
            自身.放开页面=None
        if 规格.显示未登录:
            根类='signedOut'
        else:
            根类='section'
        子=自身.未登录描述(规格) if 规格.显示未登录 else 自身.已登录描述(规格)
        return section({
            'data-dsh-css':样式模块,
            'class':根类,
            'aria-label':'账号与余额',
        },*子)

    def 未登录描述(自身,规格:账号分区规格)->list:
        '标题、说明与登录按钮'
        return [div({'data-dsh-css':样式模块,'class':'signedOutContent'},
            div({'data-dsh-css':样式模块,'class':'signedOutCopy'},
                span({
                    'data-dsh-css':样式模块,
                    'class':'signedOutTitle',
                },'当前未登录 DeepSeek Harness 账号'),
                span({
                    'data-dsh-css':样式模块,
                    'class':'signedOutDescription',
                    'role':'status',
                },规格.未登录说明),
            ),
            按钮(
                子节点='登录',
                变体='primary',
                附加类='signInButton',
                禁用=规格.是否忙碌 or not 规格.视图在,
                按下=自身.点击_登录按钮,
                额外属性={'data-dsh-css':样式模块},
            ),
        )]

    def 已登录描述(自身,规格:账号分区规格)->list:
        '身份卡、可选的账号信息链接、进行中的授权与余额卡'
        卡子=[div({'data-dsh-css':样式模块,'class':'identity'},
            span(自身.头像属性(规格),账号头像工具.账号头像({
                'avatar':规格.头像,
                'avatarFailed':规格.头像失败,
            })),
            div({'data-dsh-css':样式模块,'class':'identityCopy'},
                span({'data-dsh-css':样式模块,'class':'name'},规格.名字),
                span({
                    'data-dsh-css':样式模块,
                    'class':'status',
                    'role':'status',
                },规格.状态文),
            ),
        )]
        #有用量链接时，身份卡下面再挂一条账号信息
        if 规格.已登录 and 规格.链接用量:
            卡子.append(a({
                'class':'accountInfo',
                'data-dsh-css':样式模块,
                'href':拼接地址('/',规格.链接用量),
                'target':'_blank',
                'rel':'noopener noreferrer',
            },'更多账号信息',具名图标.右上16({'size':12})))
        区子=[div({'data-dsh-css':样式模块,'class':'card'},*卡子)]
        if 规格.活动 and 规格.授权:
            区子.append(div({'data-dsh-css':样式模块,'class':'actions'},a({
                'data-dsh-css':样式模块,
                'class':'linkButton',
                'href':授权网址工具.授权网址带主题(规格.授权,规格.色板),
                'target':'_blank',
                'rel':'noreferrer',
            },'打开浏览器')))
        区子.append(自身.余额卡描述(规格))
        return 区子

    def 头像属性(自身,规格:账号分区规格)->dict:
        '头像外框的类名与状态标记'
        属性={'data-dsh-css':样式模块,'class':'avatar'}
        if 规格.头像状态 is not None:
            属性['data-avatar-status']=规格.头像状态
        return 属性

    def 余额卡描述(自身,规格:账号分区规格)->元素:
        '余额、赠金与更多链接'
        行=[余额行(
            span({},'充值余额'),
            自身.余额值描述(规格),
        )]
        if 规格.已登录 and 规格.显示赠金:
            行.append(余额分隔线())
            行.append(余额行(
                span({},'赠金余额'),
                span({'data-dsh-css':样式模块,'class':'bonusValue'},
                    自身.赠金值描述(规格)),
            ))
        行.append(余额分隔线())
        行.append(余额行(
            span({'data-dsh-css':样式模块,'class':'secondary'},'更多'),
            div({'data-dsh-css':样式模块,'class':'links'},
                自身.平台链接描述(规格,'查询用量','linkButton'),
                自身.充值描述(规格),
            ),
        ))
        return div({'data-dsh-css':样式模块,'class':'balanceCard'},*行)

    def 余额值描述(自身,规格:账号分区规格)->元素:
        '按登录、加载和货币列给一行'
        if 规格.已登录 and len(规格.余额列)>0:
            return span({'data-dsh-css':样式模块,'class':'amount'},*规格.余额列)
        if not 规格.已登录:
            return span({'data-dsh-css':样式模块,'class':'unavailable'},'登录后查看')
        if 规格.余额未知:
            return span({'data-dsh-css':样式模块,'class':'unavailable'},'加载中…')
        return 自身.平台链接描述(规格,'前往开放平台查看','unavailableLink')

    def 赠金值描述(自身,规格:账号分区规格)->元素:
        '按货币列与加载状态给一行'
        if len(规格.赠金列)>0:
            return span({'data-dsh-css':样式模块,'class':'amount'},*规格.赠金列)
        if 规格.余额未知:
            return span({'data-dsh-css':样式模块,'class':'unavailable'},'加载中…')
        return 自身.平台链接描述(规格,'前往开放平台查看','unavailableLink')

    def 平台链接描述(自身,规格:账号分区规格,文字:str,类名:str)->元素:
        '桌面打开内嵌页，浏览器开新标签'
        属性={
            'data-dsh-css':样式模块,
            'class':类名,
            'href':规格.链接用量,
            'target':'_blank',
            'rel':'noreferrer',
            '被点击时':自身.点击_用量按钮,
        }
        if not 规格.视图在:
            属性['aria-disabled']='true'
        return a(属性,文字)

    def 充值描述(自身,规格:账号分区规格)->元素:
        '余额卡底部的充值链接'
        属性={
            'data-dsh-css':样式模块,
            'class':'linkButton primary',
            'href':规格.链接充值,
            'target':'_blank',
            'rel':'noreferrer',
            '被点击时':自身.点击_充值按钮,
        }
        if not 规格.视图在:
            属性['aria-disabled']='true'
        return a(属性,'充值')

    def 点击_用量按钮(自身,事件:object):
        '已登录的桌面改走内嵌用量页'
        规格=账号分区规格工具.读账号分区规格(自身.属性,自身.忙,自身.失败了)
        if 规格.打开平台页 is not None and 规格.已登录:
            事件.preventDefault()
            自身.显示页(规格.打开平台页,'usage')

    def 点击_充值按钮(自身,事件:object):
        '已登录的桌面改走内嵌充值页'
        规格=账号分区规格工具.读账号分区规格(自身.属性,自身.忙,自身.失败了)
        if 规格.打开平台页 is not None and 规格.已登录:
            事件.preventDefault()
            自身.显示页(规格.打开平台页,'top-up')

    def 显示页(自身,打开:可调用,页:str):
        '只保留自己仍是最新业主的那次请求'
        if 自身.放开页面 is not None:
            自身.放开页面()

        def 结束(_原因:object=None):
            '这一次不再占有页面'
            自身.放开页面=None

        自身.放开页面=打开(页,结束)

    def 点击_登录按钮(自身):
        '发起登录'
        规格=账号分区规格工具.读账号分区规格(自身.属性,自身.忙,自身.失败了)
        if 规格.开始 is not None:
            自身.执行(规格.开始)

    def 执行(自身,动作:可调用):
        '失败留在状态行上'
        自身.忙=True
        自身.失败了=False
        自身.刷新()
        try:
            动作()
        except Exception:
            自身.失败了=True
        finally:
            自身.忙=False
            自身.刷新()

    def 拆除(自身):
        '卸下平台页请求'
        if 自身.放开页面 is not None:
            自身.放开页面()
            自身.放开页面=None
        super().拆除()
