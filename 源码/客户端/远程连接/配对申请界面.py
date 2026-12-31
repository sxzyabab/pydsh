'配对申请列表与壳层吐司'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from threading import Timer as 定时器
lazy from pywebbridge.元素 import code,div,h3,header,p,section,span
lazy from ..ui_基础界面组件 import 按钮
lazy from ..ui_基础界面组件 import 状态点标记
lazy from ..ui_基础界面组件 import 吐司
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_基础界面组件 import 具名图标
lazy from .远程连接控制器 import 变化事件
lazy from .样式_远程连接分区 import 样式模块,所有样式 as 分区所有样式
lazy from .样式_配对申请 import 样式模块 as 配对样式,所有样式 as 配对所有样式

__all__=['配对申请列表','配对吐司','样式模块','所有样式']

分区样式=样式模块
所有样式=(*分区所有样式,*配对所有样式)
轮询间隔=2000#宿主 pairingRequests 的节奏，与 remote-connection 的 pollIntervalMs 默认一致


class 配对申请列表(组件):
    '设置页里的待批列表。不用 AbortSignal，自轮询宿主 pairingRequests'
    __样式表__=所有样式
    __监听事件__=(变化事件,)#审批忙闲与结果都在同一条事件上，按钮的禁用跟着换
    必需份额=('remoteConnection','审批控制器')

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只记轮询状态。列表每轮现读'
        合并=dict(属性) if isinstance(属性,dict) else {}
        合并.update(关键字参数)
        super().__init__(合并)
        自身.列表=[]
        自身.阶段='loading'
        自身.定时=None
        自身.活着=True

    def 渲染(自身)->object:
        '先读一次宿主，再按阶段与列表拼这一棵。轮询没起着就地起表'
        自身.读取()
        自身.确保轮询()
        return section({
            'data-dsh-css':分区样式,
            'class':'card '+配对样式+' section',
        },*自身.拼子())

    def 读取(自身):
        '读一次待批列表。失败留成 failed，不抛给父级'
        try:
            结果=自身.属性['remoteConnection'].pairingRequests()
            值=结果.get('value') if isinstance(结果,dict) and 'value' in 结果 else 结果
            if isinstance(结果,dict) and 结果.get('ok') is False:
                自身.阶段='failed'
            elif isinstance(值,dict):
                自身.列表=list(值.get('requests') or [])
                自身.阶段='live'
            else:
                自身.阶段='failed'
        except Exception:
            自身.阶段='failed'

    def 确保轮询(自身):
        '刷新是整棵换自己，所以每轮只保证下一拍排着，不重排'
        if not 自身.活着 or 自身.定时 is not None:
            return

        def 到点():
            '这一拍到点：先让位，刷新里会再排下一拍'
            自身.定时=None
            if 自身.活着:
                自身.刷新()

        自身.定时=定时器(轮询间隔/1000,到点)
        自身.定时.daemon=True
        自身.定时.start()

    def 拼子(自身)->list:
        '头、说明、加载与失败提示，以及每一条申请'
        忙=自身.属性['审批控制器'].读快照().是否忙碌 is True
        子=[
            header({'data-dsh-css':分区样式,'class':'cardHeader'},
                h3({'data-dsh-css':分区样式,'class':'methodTitle'},'配对申请'),
            ),
            p({'data-dsh-css':分区样式,'class':'description'},'在另一台设备上打开此应用并申请配对，核对两端配对码后再批准'),
        ]
        if 自身.阶段=='live' and len(自身.列表)>0:
            警告图标=具名图标.警告16()
            警告图标.属性['aria-hidden']='true'
            子.append(div({'data-dsh-css':分区样式,'class':'caution','role':'note'},
                span({'data-dsh-css':分区样式,'class':'cautionIcon'},警告图标),
                p({'data-dsh-css':分区样式,'class':'warning'},'批准后，该浏览器将获得此应用的完整访问权限，也可以批准其他设备'),
            ))
        if 自身.阶段=='loading':
            子.append(div({'data-dsh-css':配对样式,'class':'empty','role':'status',
                'aria-label':'正在加载配对申请'},
                状态点标记(状态='ongoing'),
            ))
        if 自身.阶段=='failed':
            子.append(div({'data-dsh-css':配对样式,'class':'notice'},
                p({'data-dsh-css':配对样式,'class':'error','role':'alert'},
                    '无法加载申请，请重试以刷新列表'),
                按钮(子节点='重试',变体='outline',尺寸='sm',
                    附加类='pairingRetry',按下=自身.点击_重试按钮),
            ))
        for 申请 in 自身.列表:
            子.append(自身.计算一条(申请,忙))
        return 子

    def 计算一条(自身,申请:dict,忙:bool)->object:
        '一条待批申请：配对码、来源 IP 与两个决定按钮'
        码=申请.get('code') or ''
        展示=码[:4]+' '+码[4:] if len(码)>=4 else 码
        标识=申请.get('id')
        return div({'data-dsh-css':配对样式,'class':'request'},
            div({'data-dsh-css':配对样式,'class':'details'},
                div({'data-dsh-css':配对样式,'class':'identity'},
                    span({'data-dsh-css':配对样式,'class':'label'},'配对码'),
                    code({'data-dsh-css':配对样式,'class':'code'},展示),
                ),
                p({'data-dsh-css':配对样式,'class':'sourceIp'},
                    span({},'来源 IP'),
                    span({},申请.get('sourceIp') or '未知'),
                ),
            ),
            div({'data-dsh-css':分区样式,'class':'cardActions '+配对样式+' actions'},
                按钮(子节点='批准',变体='primary',尺寸='sm',禁用=忙,
                    附加类='pairingDecide',按下=自身.绑决定(标识,'allow')),
                按钮(子节点='拒绝',变体='outline',尺寸='sm',禁用=忙,
                    附加类='pairingDecide',按下=自身.绑决定(标识,'deny')),
            ),
        )

    def 绑决定(自身,标识:object,结果:str)->可调用:
        '每一行配一个只认自己标识的决定'

        def 决定(事件:object=None):
            自身.属性['审批控制器'].决定(标识,结果)

        return 决定

    def 点击_重试按钮(自身,事件:object=None):
        '重读一次列表'
        自身.刷新()

    def 拆除(自身):
        '停掉轮询'
        自身.活着=False
        if 自身.定时 is not None:
            自身.定时.cancel()
            自身.定时=None
        super().拆除()


class 配对吐司(组件):
    '设置关闭后仍提示审批结果。壳层槽位里只留一条吐司'
    __样式表__=()
    __监听事件__=(变化事件,)
    必需份额=('审批控制器',)

    def 子组件(自身)->tuple:
        '有提示才有那一条吐司。序号进标识，新提示就是新的一条'
        快照=自身.属性['审批控制器'].读快照()
        提示=快照.提示
        if 提示 is None:
            return ()
        if 提示 in ('approved','denied'):
            语气='success'
        else:
            语气=None
        if 提示=='approved':
            文案='已批准申请'
        elif 提示=='denied':
            文案='已拒绝申请'
        elif 提示=='unavailable':
            文案='此申请已不在待审批状态'
        else:
            文案='无法确认审批结果，请刷新列表后再试'
        份额={'text':文案}
        if 语气 is not None:
            份额['tone']=语气
        return (('条'+str(快照.序号),吐司,份额),)

    def 渲染(自身)->object:
        '吐司的坑就是根；没有提示时交一个不占布局的空壳'
        快照=自身.属性['审批控制器'].读快照()
        if 快照.提示 is None:
            return div({'style':'display:contents'})
        坑=自身.取坑('条'+str(快照.序号))
        if 坑 is None:
            return div({'style':'display:contents'})
        return 坑
