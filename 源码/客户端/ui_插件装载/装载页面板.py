'插件装载页：官方插件、已安装组合包、它们的页，以及离开页面后仍要说的提示'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..ui_基础界面组件 import 具名图标
lazy from ..ui_基础界面组件 import 吐司
lazy from ..ui_基础界面组件 import 分段控件
lazy from ..ui_基础界面组件 import 组件
lazy from .常量 import 已安装页,内置档组合包,更多包,所有样式
lazy from ..ui_设置 import 设置解析值变了,设置文档变了,设置命名空间变了
lazy from .配置账本 import 配置账本键
lazy from .装载存储 import (
    变化事件,刷新失败提示,列表视图,更多视图,组合包视图,行视图,条目视图,
)
lazy from .装载控制规格 import 可选包次序工具,槽位账本工具
lazy from .装载面板 import 装载面板渲染
lazy from .包详情 import 包详情
lazy from .对话框 import 添加插件菜单
if 仅类型检查:
    from .装载控制规格 import 插件配置账本
    from .装载存储 import (
        装载快照,组合包快照,行快照,
        重启用提示,覆盖提示,取消提示,安装结果提示,动作失败提示,
    )

__all__=['插件装载页']

槽位变了='slots/changed'#槽位登记表广播


class 插件装载页(装载面板渲染,组件):
    '官方插件、已安装组合包、它们的页，以及这一页的提示'
    __样式表__=所有样式
    __监听事件__=(变化事件,槽位变了,设置解析值变了,设置文档变了,设置命名空间变了)

    def __init__(自身,属性:dict):
        '建跨轮状态。规格与版面每轮由 渲染 重读'
        super().__init__(属性)
        自身.规格=None
        自身.已确保=False
        自身.激活=None
        自身.高亮定时=None
        自身.状态=None
        自身.账本=None
        自身.视图=列表视图()
        自身.选中标签=None
        自身.标签表=()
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
        自身.账本=槽位账本工具.账本(规格.槽位)
        导航=规格.装载存储.读快照()
        自身.视图=导航.视图
        自身.选中标签=导航.标签
        自身.标签表=槽位账本工具.标签(规格.槽位)
        设置=规格.设置控制器
        自身.配置空间=[] if 设置 is None else 设置.描述命名空间(True)
        自身.已载=自身.状态.状态 in ('ready','error')
        自身.刷新中=自身.状态.刷新状态=='refreshing'
        自身.忙=自身.状态.状态=='loading' or 自身.刷新中
        自身.标签=自身.目标标签()
        自身.算版面()

    def 目标标签(自身)->str:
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
            if 包.名称 not in 内置档组合包
            and (包.已装 is True or 包.官方 is True or 包.错误 is not None)
        ]
        我的=[包 for 包 in 列出 if 包.官方 is not True]
        官方=[包 for 包 in 列出 if 包.官方 is True]

        def 秩(包:组合包快照)->int:
            '卡片顺序：始终展示的在前，未点名的居中，更多列表垫后'
            return 可选包次序工具.秩(包.名称)

        官方.sort(key=秩)
        钉=set()
        for 包 in 官方:
            if 包.名称 not in 更多包 or 包.启用 is True:
                钉.add(包.名称)
        自身.列出=tuple(列出)
        自身.我的=tuple(我的)
        自身.官方=tuple(官方)
        自身.扩展=tuple(包 for 包 in 官方 if 包.名称 in 钉)
        自身.更多=tuple(官方)
        # 按当前视图找出打开的包、条目或行
        打开名=None
        打开行标识=None
        if isinstance(视图,组合包视图):
            打开名=视图.名称
        elif isinstance(视图,行视图):
            打开名=视图.名称
            打开行标识=视图.行标识
        自身.打开包=None
        if 打开名 is not None:
            for 包 in 列出:
                if 包.名称==打开名:
                    自身.打开包=包
                    break
        自身.打开条目=None
        if isinstance(视图,条目视图):
            for 项 in 自身.账本.条目:
                if 项.标识==视图.标识:
                    自身.打开条目=项
                    break
        自身.打开行=None
        if 打开行标识 is not None and 自身.打开包 is not None:
            for 行 in 自身.打开包.行表:
                if 行.行标识==打开行标识:
                    自身.打开行=行
                    break
        # 决定主列表、更多和详情各显哪一块
        自身.在已安装=自身.标签==已安装页
        显示卡片=(not 自身.在已安装) or (自身.打开包 is None and 自身.打开条目 is None)
        来自更多=False
        if isinstance(视图,组合包视图):
            来自更多=视图.来自更多 or (视图.名称 in 更多包 and 视图.名称 not in 钉)
        elif isinstance(视图,行视图):
            来自更多=视图.来自更多 or (视图.名称 in 更多包 and 视图.名称 not in 钉)
        自身.显示卡片=显示卡片
        自身.显示更多=自身.在已安装 and 显示卡片 and (isinstance(视图,更多视图) or 来自更多)
        自身.显示主列表=显示卡片 and not 自身.显示更多
        自身.已安装卡片=自身.在已安装 and 显示卡片
        自身.打开包在更多=自身.打开包 is not None and 自身.打开包.官方 is True and 来自更多

    def 子组件(自身)->tuple:
        '菜单、页签、包详情与提示。对话框在 shell.overlay 上，不放进这一棵'
        声明=[
            ('菜单'+str(自身.已载),添加插件菜单,{
                'disabled':not 自身.已载,
                'openInstall':自身.规格.打开安装,
                'renderSlot':自身.规格.渲染槽,
            }),
        ]
        if 自身.显示主列表 and len(自身.标签表)>0:
            声明.append(('页签'+自身.页签内容键(),分段控件,自身.页签份额()))
        if 自身.在已安装 and 自身.已载 and 自身.打开包 is not None and 自身.打开行 is None:
            声明.append(('详情'+自身.包内容键(自身.打开包),包详情,自身.详情份额()))
        提示=自身.状态.提示
        if 提示 is not None and not isinstance(提示,刷新失败提示):
            声明.append(('吐司'+str(提示.序号),吐司,自身.吐司份额(提示)))
        return tuple(声明)

    def 页签内容键(自身)->str:
        '页签不订阅事件，标识带上选中页与整批页签，变了就重建'
        return 自身.标签+'|'+'|'.join(项.标识+'='+项.标签 for 项 in 自身.标签表)

    def 包内容键(自身,包:组合包快照)->str:
        '包详情不订阅事件，内容靠标识换。标识带上这些事实，变了就重建'
        目标=包.安装目标
        return '|'.join(str(项) for 项 in (
            包.名称,包.版本,包.启用,包.可得性,包.已装,包.可移除,包.只读理由,
            包.错误,None if 目标 is None else 目标.版本,
            自身.打开包在更多,包.名称 in 自身.账本.组合包,
        ))

    def 页签份额(自身)->dict:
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

    def 详情份额(自身)->dict:
        '组合包页。行区实例由包详情自己保'
        组合包=自身.打开包
        规格=自身.规格
        份额={
            'pkg':组合包,'resolveText':规格.解析文本,
            'busy':自身.包忙(自身.状态,组合包),
            'renderSlot':规格.渲染槽,'inMore':自身.打开包在更多,
            'configured':组合包.名称 in 自身.账本.组合包,
            'toggle':None,'configure':{'has':自身.行有配置(自身.账本,组合包),
                'open':自身.开行(组合包,自身.打开包在更多)},
            'onBack':自身.包回层(组合包,自身.打开包在更多),
            'onSetEnabled':自身.改启用(组合包.名称),
            'onUninstall':自身.去卸载(组合包.名称),
            'onUpdate':自身.去更新(组合包.名称),
        }
        if 组合包.启用 is True:
            份额['toggle']={'busy':自身.行是否忙(自身.状态,组合包),
                'onSetEnabled':自身.设行}
        return 份额

    def 吐司份额(自身,提示:重启用提示|覆盖提示|取消提示|安装结果提示|动作失败提示)->dict:
        '一条插件页提示。停留时长随字数放宽，最长八秒'
        句=提示.说明()
        return {
            'text':句,'icon':具名图标.警告16({'size':16}),
            'holdMs':min(8000,max(3000,len(句)*80)),
            'onDone':自身.规格.关掉提示,
        }

    def 换页(自身,下一:str):
        '切到选中的页'
        自身.规格.设标签(下一)

    def 点击_刷新按钮(自身,_事件:object=None):
        '再读插件'
        自身.规格.刷新插件()

    def 回列表(自身,_事件:object=None):
        '回到主列表'
        自身.规格.设视图(列表视图())

    def 去更多(自身,_事件:object=None):
        '打开更多列表'
        自身.规格.设视图(更多视图())

    def 打开包名(自身,包名:str):
        '切到已安装并打开组合包'
        自身.规格.设标签(已安装页)
        自身.规格.设视图(组合包视图(名称=包名))

    def 关掉引导(自身,_事件:object=None):
        '丢掉这次启用引导'
        自身.激活=None
        自身.刷新()

    def 开条目(自身,身份:str)->可调用:
        '打开官方插件页'

        def 打开(_事件:object=None):
            '打开官方插件页'
            自身.规格.设视图(条目视图(标识=身份))

        return 打开

    def 包回层(自身,组合包:组合包快照,来自更多:bool)->可调用:
        '回到这个组合包'

        def 回包(_事件:object=None):
            '回到组合包页'
            自身.规格.设视图(组合包视图(名称=组合包.名称,来自更多=来自更多))

        return 回包

    def 列表回层(自身)->可调用:
        '回到卡片列表'

        def 回列表页(_事件:object=None):
            '回到卡片列表'
            自身.规格.设视图(列表视图())

        return 回列表页

    def 打开激活详情(自身,包名:str,来自更多:bool)->可调用:
        '关掉引导并打开这个包'

        def 打开(_事件:object=None):
            '关掉引导并打开这个包'
            自身.激活=None
            自身.规格.设视图(组合包视图(名称=包名,来自更多=来自更多))

        return 打开

    def 启用刚装(自身,_事件:object=None):
        '记下引导并启用刚装上的包'
        自身.激活=自身.状态.安装.已安装
        自身.规格.启用已安装()

    def 表单于(自身,身份:str)->dict|None:
        '这一页的配置表单。镜像里没有这个命名空间就不给'
        配置空间=自身.配置空间
        if 配置空间 is None:
            return None
        命中=False
        for 项 in 配置空间:
            if 项.命名空间==身份:
                命中=True
                break
        if 命中 is not True:
            return None
        表单=自身.规格.取配置表单(身份)

        def 提交(操作:list,修订:int|None)->bool:
            '按读到的修订提交'
            return 表单.按路径改写(操作,修订)

        return {'state':表单.读描述(),'mutate':提交}

    def 包忙(自身,状态:装载快照,组合包:组合包快照)->bool:
        '包本身忙，或它的安装还在飞'
        if 状态.忙(组合包.名称):
            return True
        主体=状态.安装.主体
        return (主体 is not None and 主体.名称==组合包.名称
            and (状态.安装.是否待决() or 状态.安装.阶段=='checking'))

    def 行忙(自身,状态:装载快照,行:行快照)->bool:
        '这一行是否正在写'
        return 行.入口标识 is not None and 状态.行忙(行.入口标识)

    def 行是否忙(自身,状态:装载快照,组合包:组合包快照)->可调用:
        '包或这一行正在写。行区的忙态回调'

        def 问(行:行快照)->bool:
            '这一行是否忙'
            return 自身.包忙(状态,组合包) or 自身.行忙(状态,行)

        return 问

    def 行有配置(自身,账本:插件配置账本,组合包:组合包快照)->可调用:
        '这一行是否登记了自己的页。行区的有页回调'

        def 问(行:行快照)->bool:
            '这一行有配置页'
            return 配置账本键.行配置键(组合包.名称,行.行标识) in 账本.行配置键

        return 问

    def 设行(自身,行节点:行快照,启用:bool):
        '有活入口才启停'
        if 行节点.入口标识 is not None:
            自身.规格.设行启用(行节点.入口标识,启用)

    def 开行(自身,组合包:组合包快照,来自更多:bool)->可调用:
        '打开这一行'

        def 开(行:行快照):
            '打开这一行的配置页'
            自身.规格.设视图(行视图(名称=组合包.名称,行标识=行.行标识,来自更多=来自更多))

        return 开

    def 改启用(自身,包名:str)->可调用:
        '启停这个包'

        def 改(启用:bool):
            '启停这个包'
            自身.规格.设启用(包名,启用)

        return 改

    def 去卸载(自身,包名:str)->可调用:
        '请求卸载'

        def 去(_事件:object=None):
            '请求卸载'
            自身.规格.卸载包(包名)

        return 去

    def 去更新(自身,包名:str)->可调用:
        '请求更新'

        def 去(_事件:object=None):
            '请求更新'
            自身.规格.更新包(包名)

        return 去

    def 拆除(自身):
        '停掉清高亮的定时'
        if 自身.高亮定时 is not None:
            自身.高亮定时()
            自身.高亮定时=None
        super().拆除()
