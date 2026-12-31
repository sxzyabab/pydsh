'访问地址、二维码登录与配对审批。本迁移不嵌 qrcode.react，邀请 URL 明文展示'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import code,div,h2,h3,header,li,ol,p,section,span
lazy from ..ui_基础界面组件 import 按钮
lazy from ..ui_基础界面组件 import 状态点标记
lazy from ..ui_基础界面组件 import 具名图标
lazy from ..ui_基础界面组件 import 组件
lazy from .远程连接控制器 import 变化事件
lazy from .配对申请界面 import 配对申请列表
lazy from .样式_远程连接分区 import 样式模块,所有样式 as 分区样式表
if 仅类型检查:
    from .远程连接控制器 import 连接状态
    from .登录链接控制器 import 登录链接状态
    from .配对审批 import 审批状态

__all__=[
    '远程连接分区','部署快照','连接快照','链接快照','审批快照',
    '远程连接规格','读部署快照','读连接快照','读链接快照','读审批快照',
    '读远程连接规格','样式模块','所有样式',
]

所有样式=分区样式表
忙阶段=('loading','creating','cancelling')
有票阶段=('pending',)
旧票阶段=('used','expired','replaced')


@数据类(frozen=True)
class 部署快照:
    '''部署信息。
    availability 缺席时是空串。
    url 缺席或为 None 时没有地址。
    loginUrlAllowed 只有 True 才算允许登录链接。
    '''
    可用性:str
    地址:object
    登录地址允许:bool

    def 是可用(自身)->bool:
        '只有 available 才算部署可用'
        return 自身.可用性=='available'

    def 是http(自身)->bool:
        '地址是明文 http 时提示凭据风险'
        return type(自身.地址) is str and 自身.地址.startswith('http:')


@数据类(frozen=True)
class 连接快照:
    '''连接控制器快照。
    phase 缺席时是空串。
    deployment 缺席或不是 dict 时没有部署。
    ticket、error、remainingSeconds 缺席时没有。
    retainDetails 只有 True 才算保留细节。
    '''
    阶段:str
    部署:部署快照|None
    邀请票据:object
    错误:object
    剩余秒:object
    保留细节:bool

    def 加载中(自身)->bool:
        '首屏还没拿到部署'
        return 自身.阶段=='loading' and 自身.部署 is None

    def 可用(自身)->bool:
        '部署可用'
        return 自身.部署 is not None and 自身.部署.是可用()

    def 忙(自身)->bool:
        '生成、取消与首读期间按钮都不可按'
        return 自身.阶段 in 忙阶段


@数据类(frozen=True)
class 链接快照:
    '登录链接快照。phase 缺席时是空串，url、copied 缺席时没有'
    阶段:str
    地址:object
    已复制:bool


@数据类(frozen=True)
class 审批快照:
    '配对审批快照。available 与 busy 都只有 True 才算'
    可用:bool
    是否忙碌:bool


@数据类(frozen=True)
class 远程连接规格:
    '这一轮三个控制器与它们的方法。方法都在，动作直接调用'
    读连接:可调用
    读链接:可调用
    读审批:可调用
    创建邀请:可调用|None=None
    取消邀请:可调用|None=None
    重读部署:可调用|None=None
    复制链接:可调用|None=None


def 读部署快照(原文:object)->部署快照|None:
    '部署原文只在这里读一次'
    if type(原文) is not dict:
        return None
    可用性=原文.get('availability')
    return 部署快照(
        可用性='' if 可用性 is None else str(可用性),
        地址=原文.get('url'),
        登录地址允许=原文.get('loginUrlAllowed') is True,
    )


def 读连接快照(状态:连接状态)->连接快照:
    '连接状态只在这里读一次'
    return 连接快照(
        阶段=状态.阶段,
        部署=读部署快照(状态.部署),
        邀请票据=状态.邀请票据,
        错误=状态.错误,
        剩余秒=状态.剩余秒,
        保留细节=状态.保留细节 is True,
    )


def 读链接快照(状态:登录链接状态)->链接快照:
    '登录链接状态只在这里读一次'
    return 链接快照(
        阶段=状态.阶段,
        地址=状态.网址,
        已复制=状态.已复制 is True,
    )


def 读审批快照(状态:审批状态)->审批快照:
    '审批状态只在这里读一次'
    return 审批快照(
        可用=状态.可用 is True,
        是否忙碌=状态.是否忙碌 is True,
    )


def 读远程连接规格(属性:object)->远程连接规格:
    '份额只在这里读一次。三个控制器缺席时抛 KeyError，宿主必须给'
    if type(属性) is not dict:
        raise TypeError('远程连接分区份额必须是 dict')
    邀请=属性['邀请控制器']
    链接=属性['链接控制器']
    审批=属性['审批控制器']
    return 远程连接规格(
        读连接=邀请.读快照,
        读链接=链接.读快照,
        读审批=审批.读快照,
        创建邀请=邀请.创建,
        取消邀请=邀请.取消,
        重读部署=邀请.加载,
        复制链接=链接.复制,
    )


def 读票地址(票:object)->str:
    '票据地址。票据缺席或不是 dict 时是空串'
    if type(票) is not dict:
        return ''
    网址=票.get('url')
    return '' if 网址 is None else str(网址)


class 警示块(div):
    '带图标的警示块。正文由调用方给，需要读屏播报时传角色'
    def __init__(自身,*正文:object,角色:str|None=None):
        属性={'data-dsh-css':样式模块,'class':'caution'}
        if 角色 is not None:
            属性['role']=角色
        super().__init__(属性,
            span({'data-dsh-css':样式模块,'class':'cautionIcon',
                'aria-hidden':'true'},具名图标.警告16()),
            div({'data-dsh-css':样式模块,'class':'cautionBody'},*正文),
        )


class 远程连接分区(组件):
    '设置里的远程连接正文'
    __样式表__=分区样式表
    必需份额=('邀请控制器','链接控制器','审批控制器')
    __监听事件__=(变化事件,)#三个控制器的快照都在这条事件上换

    def 子组件(自身)->tuple:
        '审批可用时才安放待批列表。它自己轮询，也自己听审批事件'
        属性=自身.属性
        审批=读审批快照(属性['审批控制器'].读快照())
        if 审批.可用 is not True:
            return ()
        return (('待批列表',配对申请列表,属性),)

    def 渲染(自身)->object:
        '按部署、链接与审批快照铺正文。待批列表由渲染器安放，这里只放位置'
        规格=读远程连接规格(自身.属性)
        连接=读连接快照(规格.读连接())
        链接=读链接快照(规格.读链接())
        壳属性={
            'class':'section',
            'data-dsh-css':样式模块,
            'aria-label':'远程连接',
        }
        if 连接.加载中():
            根子=[div({'data-dsh-css':样式模块,'class':'loading'},
                状态点标记(状态='ongoing',边长=20))]
        else:
            根子=[h2({'data-dsh-css':样式模块,'class':'title'},
                '远程连接')]
            提示=自身.计算连接提示(连接)
            if 提示 is not None:
                根子.append(提示)
            根子.append(自身.计算访问地址(连接,链接))
            if 连接.可用():
                根子.append(自身.计算二维码卡(连接))
        坑=自身.取坑('待批列表')
        if 坑 is not None:
            根子.append(坑)
        return section(壳属性,*根子)

    def 计算连接提示(自身,连接:连接快照)->object|None:
        '可用时是说明，不可用时是警告与步骤'
        部署=连接.部署
        if 部署 is None:
            return None
        if 部署.是可用():
            return p({'data-dsh-css':样式模块,'class':'intro'},
                '通过以下方式，在其他设备上登录并使用 DeepSeek Harness。')
        if 部署.可用性=='':
            行=[
                '当前地址无法用于跨设备登录。请用另一台设备能访问的地址重新启动服务。',
                '两台设备在同一局域网时，可用局域网 IP。',
                '通过 VPN 或公网访问时，可用已开通访问的 VPN 地址或公网 IP。',
            ]
        elif 部署.可用性=='untrusted-host':
            行=['请先将此访问地址加入 Host 的可信主机配置，才能使用下方的登录方式']
        else:
            raise KeyError(部署.可用性)
        正文=[p({'data-dsh-css':样式模块,'class':'warning'},行[0])]
        if len(行)>1:
            项=[]
            for 步 in 行[1:]:
                项.append(li({},步))
            正文.append(ol({
                'data-dsh-css':样式模块,
                'class':'warning warningList',
            },*项))
        return 警示块(*正文,角色='status')

    def 计算二维码卡(自身,连接:连接快照)->object:
        '二维码登录卡。邀请 URL 明文展示'
        阶段=连接.阶段
        票=连接.邀请票据
        错误=连接.错误
        忙=连接.忙()
        部署=连接.部署
        if 部署 is None:
            http=False
        else:
            http=部署.是http()
        if 阶段 in 有票阶段 and 票 is not None:
            可见票=票
        else:
            可见票=None
        重生成=(
            票 is not None
            or 连接.保留细节
            or 阶段 in 旧票阶段
        )
        动作=[]
        动作.append(按钮(
            子节点='重新生成' if 重生成 else '生成二维码',
            变体='primary',尺寸='sm',禁用=忙,
            按下=自身.点击_创建按钮,
        ))
        if 票 is not None or 阶段=='creating':
            动作.append(按钮(
                子节点='取消',
                变体='outline',尺寸='sm',禁用=忙,
                按下=自身.点击_取消按钮,
            ))
        动作区=div({'data-dsh-css':样式模块,'class':'cardActions'},*动作)
        头=header({'data-dsh-css':样式模块,'class':'cardHeader'},
            h3({'data-dsh-css':样式模块,'class':'methodTitle'},
                '二维码登录'),
            动作区,
        )
        体子=[]
        if 阶段 not in ('ready','cancelled'):
            if 可见票 is not None or 忙:
                符=[]
                if 可见票 is not None:
                    符.append(code({
                        'data-dsh-css':样式模块,
                        'class':'qrUrl',
                        'aria-label':'一次性登录二维码',
                    },读票地址(可见票)))
                if 忙:
                    if 阶段=='loading':
                        阶段文='正在加载远程连接'
                    elif 阶段=='creating':
                        阶段文='正在生成登录二维码'
                    elif 阶段=='cancelling':
                        阶段文='正在取消登录二维码'
                    else:
                        raise KeyError(阶段)
                    符.append(div({
                        'data-dsh-css':样式模块,
                        'class':'progress',
                        'role':'status',
                        'aria-label':阶段文,
                    },状态点标记(状态='ongoing',边长=20)))
                体子.append(div({
                    'data-dsh-css':样式模块,
                    'class':'symbol',
                },*符))
            字段=[]
            if 可见票 is not None or 忙:
                if 可见票 is not None or 连接.保留细节:
                    细节类='field'
                else:
                    细节类='field placeholder'
                字段.append(div({
                    'data-dsh-css':样式模块,
                    'class':细节类,
                },
                    p({'data-dsh-css':样式模块,'class':'qrDetails'},
                        span({
                            'data-dsh-css':样式模块,
                            'class':'countdown',
                            'role':'timer',
                            'aria-live':'off',
                        },f'{0 if 连接.剩余秒 is None else 连接.剩余秒} 秒后过期'),
                    ),
                    自身.计算凭据警告(http,'qr'),
                ))
            if 阶段=='expired':
                字段.append(警示块(
                    p({'data-dsh-css':样式模块,'class':'warning'},
                        '二维码已过期，请生成新二维码登录'),
                    角色='status',
                ))
            if 阶段 in ('used','replaced'):
                if 阶段=='used':
                    阶段句='二维码已使用，请在手机上确认是否已登录'
                else:
                    阶段句='此二维码已被替换，请生成新二维码继续'
                字段.append(p({
                    'data-dsh-css':样式模块,
                    'class':'notice',
                    'role':'status',
                },阶段句))
            if 错误 is not None:
                if 错误=='createFailed':
                    错误句='无法确认二维码是否生成，可能仍有有效二维码；生成新二维码会将其替换'
                elif 错误=='cancelFailed':
                    错误句='无法确认是否已取消，此二维码可能仍然有效，请重试取消'
                elif 错误=='loadFailed':
                    错误句='无法加载远程连接设置，请重试'
                elif 错误=='statusFailed':
                    错误句='无法确认二维码状态，它可能仍然有效，请重试或取消'
                else:
                    raise KeyError(错误)
                字段.append(p({
                    'data-dsh-css':样式模块,
                    'class':'error',
                    'role':'alert',
                },错误句))
                if 错误 in ('loadFailed','statusFailed'):
                    字段.append(div({
                        'data-dsh-css':样式模块,
                        'class':'actions',
                    },按钮(
                        子节点='重试',变体='outline',尺寸='sm',
                        按下=自身.点击_重载按钮,
                    )))
            体子.append(div({
                'data-dsh-css':样式模块,
                'class':'field',
            },*字段))
        孩子=[头]
        if 体子:
            孩子.append(div({
                'data-dsh-css':样式模块,
                'class':'cardBody',
            },*体子))
        属性={
            'data-dsh-css':样式模块,
            'class':'card',
            'aria-label':'二维码登录',
        }
        if 忙:
            属性['aria-busy']=True
        return section(属性,*孩子)

    def 计算访问地址(自身,连接:连接快照,链接:链接快照)->object:
        '访问地址卡。允许凭据链接且拿到链接时展示私密地址'
        部署=连接.部署
        错误=连接.错误
        if 部署 is not None and 部署.登录地址允许:
            凭据网址=链接.地址
        else:
            凭据网址=None
        if 部署 is not None:
            http=部署.是http()
        else:
            http=False
        子=[header({'data-dsh-css':样式模块,'class':'header'},
            h3({'data-dsh-css':样式模块,'class':'methodTitle'},
                '访问地址'))]
        if 部署 is not None and not 部署.是可用() and 错误 is not None:
            if 错误=='createFailed':
                错误句='无法确认二维码是否生成，可能仍有有效二维码；生成新二维码会将其替换'
            elif 错误=='cancelFailed':
                错误句='无法确认是否已取消，此二维码可能仍然有效，请重试取消'
            elif 错误=='loadFailed':
                错误句='无法加载远程连接设置，请重试'
            elif 错误=='statusFailed':
                错误句='无法确认二维码状态，它可能仍然有效，请重试或取消'
            else:
                raise KeyError(错误)
            子.append(p({
                'data-dsh-css':样式模块,
                'class':'error',
                'role':'alert',
            },错误句))
            子.append(div({'data-dsh-css':样式模块,'class':'actions'},
                按钮(
                    子节点='重试',变体='outline',尺寸='sm',
                    按下=自身.点击_重载按钮,
                )))
        if 部署 is not None:
            if 凭据网址 is not None:
                展示=凭据网址
            else:
                展示=部署.地址
            if 展示 is None:
                展示=''
            子.append(div({'data-dsh-css':样式模块,'class':'linkRow'},
                div({'data-dsh-css':样式模块,'class':'linkPreview'},
                    code({
                        'data-dsh-css':样式模块,
                        'class':'linkUrl',
                    },展示)),
                按钮(
                    子节点='复制链接',变体='outline',尺寸='sm',
                    禁用=链接.阶段=='copying',
                    按下=自身.点击_复制链接按钮,
                ),
            ))
        if 凭据网址 is not None and 链接.已复制:
            子.append(自身.计算凭据警告(http,'link'))
        return section({
            'data-dsh-css':样式模块,
            'class':'card',
            'aria-label':'访问地址',
        },*子)

    def 计算凭据警告(自身,http:bool,方式:str)->object:
        '凭据地址的警告。明文 http 时再加一条'
        if 方式=='qr':
            标题='请勿分享登录二维码'
            正文='二维码使用或过期前，持有它的人都可以登录，请勿传播'
        else:
            标题='请勿公开分享登录链接'
            正文='此链接包含登录凭据，能访问此地址的人可凭链接登录，请仅发送给自己的设备，勿公开分享；重启服务后链接失效'
        子=[
            p({'data-dsh-css':样式模块,'class':'cautionTitle'},
                标题),
            p({'data-dsh-css':样式模块,'class':'warning'},
                正文),
        ]
        if http:
            子.append(p({'data-dsh-css':样式模块,'class':'warning'},
                'HTTP 会明文传输登录凭据，请仅在可信网络中使用'))
        return 警示块(*子)

    def 点击_创建按钮(自身,事件:object=None):
        '生成邀请'
        规格=读远程连接规格(自身.属性)
        if 规格.创建邀请 is not None:
            规格.创建邀请()

    def 点击_取消按钮(自身,事件:object=None):
        '取消邀请'
        规格=读远程连接规格(自身.属性)
        if 规格.取消邀请 is not None:
            规格.取消邀请()

    def 点击_重载按钮(自身,事件:object=None):
        '重读部署与邀请'
        规格=读远程连接规格(自身.属性)
        if 规格.重读部署 is not None:
            规格.重读部署()

    def 点击_复制链接按钮(自身,事件:object=None):
        '复制登录链接'
        规格=读远程连接规格(自身.属性)
        if 规格.复制链接 is not None:
            规格.复制链接()
