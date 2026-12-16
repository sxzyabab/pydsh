'插件装载页：官方插件、已安装组合包、它们的页，以及离开页面后仍要说的提示'
from pywebbridge.元素 import section
from ..ui_基础界面组件 import 图标警告16
from ..ui_基础界面组件 import 吐司
from ..ui_基础界面组件 import 分段控件
from ..ui_基础界面组件 import 组件
from .常量 import 已安装页,内置档组合包,更多包,样式模块,所有样式
from .呈现 import 包展示信息,提示说明
from ..ui_设置 import 设置解析值变了,设置文档变了,设置命名空间变了
from .配置账本 import 行配置键
from .装载存储 import 是否安装待决,行键,变化事件
from .装载控制规格 import 读装载页规格,可选包秩,读配置账本,读插件标签
from .装载面板 import 装载面板渲染
from .包详情 import 包详情
from .对话框 import 添加插件菜单

__all__=['插件装载页']

槽位变了='slots/changed'#槽位登记表广播


class 插件装载页(装载面板渲染,组件):
    '官方插件、已安装组合包、它们的页，以及这一页的提示'
    __样式表__=所有样式
    __监听事件__=(变化事件,槽位变了,设置解析值变了,设置文档变了,设置命名空间变了)

    def __init__(自身,属性):
        '建跨轮状态。规格与版面每轮由 渲染 重读'
        super().__init__(属性)
        自身.规格=None
        自身.已确保=False
        自身.激活=None
        自身.高亮定时=None
        自身.状态=None
        自身.账本=None
        自身.视图=None
        自身.选中标签=None
        自身.标签表=[]
        自身.配置空间=None
        自身.标签=已安装页
        自身.忙=False
        自身.已载=False
        自身.刷新中=False
        自身.包图标失败={}
        自身.读状态()

    def 读状态(自身):
        '读全部来源并算这一轮的分组与版面。读是本地 Python，不产生往返'
        规格=自身.规格
        自身.状态=规格.控制器.读快照()
        自身.账本=读配置账本(规格.槽位)
        导航=规格.装载存储.读快照()
        自身.视图=导航.视图
        自身.选中标签=导航.标签
        自身.标签表=读插件标签(规格.槽位)
        设置=规格.设置控制器
        自身.配置空间=[] if 设置 is None else 设置.describe({'redactSecrets':True})
        自身.已载=自身.状态.状态 in ('ready','error')
        自身.刷新中=自身.状态.刷新状态=='refreshing'
        自身.忙=自身.状态.状态=='loading' or 自身.刷新中
        自身.标签=自身.目标标签()
        自身.算版面()

    def 目标标签(自身):
        '选中的页不在了就回已安装。有高亮时也回已安装'
        选中=自身.选中标签
        标签=选中 if any(项.标识==选中 for 项 in 自身.标签表) else 已安装页
        if 自身.状态.高亮 is not None and 标签!=已安装页:
            return 已安装页
        return 标签

    def 算版面(自身):
        '这一轮的分组、打开项与显示哪一块'
        # 从快照分出我的包和官方包，钉住要露出的官方包
        状态=自身.状态
        视图=自身.视图
        列出=[
            包 for 包 in 状态.包表
            if 包['name'] not in 内置档组合包
            and (包.get('installed') is True or 包.get('official') is True or 包.get('error') is not None)
        ]
        我的=[包 for 包 in 列出 if 包.get('official') is not True]
        官方=[包 for 包 in 列出 if 包.get('official') is True]
        官方.sort(key=可选包秩)
        钉=set()
        for 包 in 官方:
            if 包['name'] not in 更多包 or 包.get('enabled') is True:
                钉.add(包['name'])
        自身.列出=列出
        自身.我的=我的
        自身.官方=官方
        自身.扩展=[包 for 包 in 官方 if 包['name'] in 钉]
        自身.更多=list(官方)
        # 按当前视图找出打开的包、条目或行
        自身.打开包=None
        if 视图['kind'] in ('package','row'):
            for 包 in 列出:
                if 包['name']==视图['name']:
                    自身.打开包=包
                    break
        自身.打开条目=None
        if 视图['kind']=='item':
            for 项 in 自身.账本.条目:
                if 项.标识==视图['id']:
                    自身.打开条目=项
                    break
        自身.打开行=None
        if 视图['kind']=='row' and 自身.打开包 is not None:
            for 行 in 自身.打开包['rows']:
                if 行['rowId']==视图['rowId']:
                    自身.打开行=行
                    break
        # 决定主列表、更多和详情各显哪一块
        自身.在已安装=自身.标签==已安装页
        显示卡片=(not 自身.在已安装) or (自身.打开包 is None and 自身.打开条目 is None)
        来自更多=(视图['kind'] in ('package','row')) and (视图.get('from')=='more' or (视图.get('name') in 更多包 and 视图.get('name') not in 钉))
        自身.显示卡片=显示卡片
        自身.显示更多=自身.在已安装 and 显示卡片 and (视图['kind']=='more' or 来自更多)
        自身.显示主列表=显示卡片 and not 自身.显示更多
        自身.已安装卡片=自身.在已安装 and 显示卡片
        自身.打开包在更多=自身.打开包 is not None and 自身.打开包.get('official') is True and 来自更多

    def 子组件(自身):
        '菜单、页签、包详情与提示。对话框在 shell.overlay 上，不放进这一棵'
        声明=[
            ('菜单'+str(自身.已载),添加插件菜单,{
                'disabled':not 自身.已载,
                'openInstall':自身.规格.打开安装,
                'renderSlot':自身.规格.渲染槽,
            }),
        ]
        if 自身.显示主列表 and len(自身.标签表)>0:
            声明.append(('页签'+自身.页签签名(),分段控件,自身.页签份额()))
        if 自身.在已安装 and 自身.已载 and 自身.打开包 is not None and 自身.打开行 is None:
            声明.append(('详情'+自身.包签名(自身.打开包),包详情,自身.详情份额()))
        提示=自身.状态.提示
        if 提示 is not None and 提示['kind']!='refresh-failed':
            声明.append(('吐司'+str(提示.get('seq')),吐司,自身.吐司份额(提示)))
        return tuple(声明)

    def 页签签名(自身):
        '页签不订阅事件，标识带上选中页与整批页签，变了就重建'
        return 自身.标签+'|'+'|'.join(项.标识+'='+项.标签 for 项 in 自身.标签表)

    def 包签名(自身,包):
        '包详情不订阅事件，内容靠标识换。标识带上这些事实，变了就重建'
        目标=包.get('installTarget')
        return '|'.join(str(项) for 项 in (
            包['name'],包.get('version'),包.get('enabled'),包.get('availability'),
            包.get('installed'),包.get('removable'),包.get('readOnlyReason'),
            包.get('error'),None if 目标 is None else 目标.get('version'),
            自身.打开包在更多,包['name'] in 自身.账本.组合包,
        ))

    def 页签份额(自身):
        '已安装与贡献的页。选中项由当前份额决定'
        项列=[{
            'value':已安装页,'label':'已安装',
            'id':'plugins-tab-installed','panelId':'plugins-panel-installed',
        }]
        for 项 in 自身.标签表:
            项列.append({
                'value':项.标识,'label':项.标签,
                'id':'plugins-tab-'+项.标识,'panelId':'plugins-panel-'+项.标识,
            })
        return {
            'class':'pageTabList','label':'插件视图',
            'value':自身.标签,'onChange':自身.换页,'options':项列,'variant':'tabs',
        }

    def 详情份额(自身):
        '组合包页。行区实例由包详情自己保'
        组合包=自身.打开包
        规格=自身.规格
        份额={
            'pkg':组合包,'resolveText':规格.解析文本,
            'busy':自身.包忙(自身.状态,组合包),
            'renderSlot':规格.渲染槽,'inMore':自身.打开包在更多,
            'configured':组合包['name'] in 自身.账本.组合包,
            'toggle':None,'configure':{'has':自身.行有配置(自身.账本,组合包),
                'open':自身.开行(组合包,自身.打开包在更多)},
            'onBack':自身.包回层(组合包,自身.打开包在更多),
            'onSetEnabled':自身.改启用(组合包['name']),
            'onUninstall':自身.去卸载(组合包['name']),
            'onUpdate':自身.去更新(组合包['name']),
        }
        if 组合包.get('enabled') is True:
            份额['toggle']={'busy':自身.行是否忙(自身.状态,组合包),
                'onSetEnabled':自身.设行}
        return 份额

    def 吐司份额(自身,提示):
        '一条插件页提示。停留时长随字数放宽，最长八秒'
        句=提示说明(提示)
        return {
            'text':句,'icon':图标警告16({'size':16}),
            'holdMs':min(8000,max(3000,len(句)*80)),
            'onDone':自身.规格.关掉提示,
        }

    def 换页(自身,下一):
        '切到选中的页'
        自身.规格.设标签(下一)

    def 点击_刷新按钮(自身,_事件=None):
        '再读插件'
        自身.规格.刷新插件()

    def 回列表(自身,_事件=None):
        '回到主列表'
        自身.规格.设视图({'kind':'list'})

    def 去更多(自身,_事件=None):
        '打开更多列表'
        自身.规格.设视图({'kind':'more'})

    def 打开包名(自身,包名):
        '切到已安装并打开组合包'
        自身.规格.设标签(已安装页)
        自身.规格.设视图({'kind':'package','name':包名})

    def 关掉引导(自身,_事件=None):
        '丢掉这次启用引导'
        自身.激活=None
        自身.刷新()

    def 开条目(自身,身份):
        '打开官方插件页'

        def 打开(_事件=None):
            '打开官方插件页'
            自身.规格.设视图({'kind':'item','id':身份})

        return 打开

    def 包回层(自身,组合包,来自更多):
        '回到这个组合包'

        def 回包(_事件=None):
            '回到组合包页'
            视图值={'kind':'package','name':组合包['name']}
            if 来自更多:
                视图值['from']='more'
            自身.规格.设视图(视图值)

        return 回包

    def 列表回层(自身):
        '回到卡片列表'

        def 回列表页(_事件=None):
            '回到卡片列表'
            自身.规格.设视图({'kind':'list'})

        return 回列表页

    def 打开激活详情(自身,包名,来自更多):
        '关掉引导并打开这个包'

        def 打开(_事件=None):
            '关掉引导并打开这个包'
            自身.激活=None
            视图值={'kind':'package','name':包名}
            if 来自更多:
                视图值['from']='more'
            自身.规格.设视图(视图值)

        return 打开

    def 启用刚装(自身,_事件=None):
        '记下引导并启用刚装上的包'
        自身.激活=自身.状态.安装.已安装
        自身.规格.启用已安装()

    def 表单于(自身,身份):
        '这一页的配置表单。镜像里没有这个命名空间就不给'
        配置空间=自身.配置空间
        if 配置空间 is None:
            return None
        命中=False
        for 项 in 配置空间:
            if 项['ns']==身份:
                命中=True
                break
        if 命中 is not True:
            return None
        表单=自身.规格.取配置表单(身份)

        def 提交(操作,修订):
            '按读到的修订提交'
            return 表单.mutate(操作,修订)

        return {'state':表单.读描述(),'mutate':提交}

    def 包忙(自身,状态,组合包):
        '包本身忙，或它的安装还在飞'
        if 组合包['name'] in 状态.忙碌表:
            return True
        主体=状态.安装.主体
        return 主体 is not None and 主体.get('name')==组合包['name'] and (是否安装待决(状态.安装.阶段) or 状态.安装.阶段=='checking')

    def 行忙(自身,状态,行):
        '这一行是否正在写'
        return 行.get('entryId') is not None and 行键(行['entryId']) in 状态.忙碌表

    def 行是否忙(自身,状态,组合包):
        '包或这一行正在写。行区的忙态回调'

        def 问(行):
            '这一行是否忙'
            return 自身.包忙(状态,组合包) or 自身.行忙(状态,行)

        return 问

    def 行有配置(自身,账本,组合包):
        '这一行是否登记了自己的页。行区的有页回调'

        def 问(行):
            '这一行有配置页'
            return 行配置键(组合包['name'],行['rowId']) in 账本.行配置键

        return 问

    def 设行(自身,行节点,启用):
        '有活入口才启停'
        if 行节点.get('entryId') is not None:
            自身.规格.设行启用(行节点['entryId'],启用)

    def 开行(自身,组合包,来自更多):
        '打开这一行'

        def 开(行):
            '打开这一行的配置页'
            视图值={'kind':'row','name':组合包['name'],'rowId':行['rowId']}
            if 来自更多:
                视图值['from']='more'
            自身.规格.设视图(视图值)

        return 开

    def 改启用(自身,包名):
        '启停这个包'

        def 改(启用):
            '启停这个包'
            自身.规格.设启用(包名,启用)

        return 改

    def 去卸载(自身,包名):
        '请求卸载'

        def 去(_事件=None):
            '请求卸载'
            自身.规格.卸载包(包名)

        return 去

    def 去更新(自身,包名):
        '请求更新'

        def 去(_事件=None):
            '请求更新'
            自身.规格.更新包(包名)

        return 去

    def 拆除(自身):
        '停掉清高亮的定时'
        if 自身.高亮定时 is not None:
            自身.高亮定时()
            自身.高亮定时=None
        super().拆除()
