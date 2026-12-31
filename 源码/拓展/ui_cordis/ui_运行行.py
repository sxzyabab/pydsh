'一次 Cordis 激活结果。运行中给包的业务视图留座位'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import div,pre,span
lazy from ...客户端.ui_基础界面组件 import 组件
lazy from .卡片模型 import 运行卡,卡片工具
lazy from .状态 import 状态工具,清单变了,运行卡变了,运行卡指针
lazy from .ui_准备行 import 准备卡
lazy from .ui_构件 import 代码图标,分隔点,行图标座
lazy from .槽位 import 业务视图槽
lazy from .样式_运行行 import 样式模块,所有样式
lazy from ...客户端.ui_基础界面组件 import 文字闪烁所有样式

__all__=['运行行']

读数文=frozendict({
    'idle':'待激活',
    'awaiting-approval':'待审批',
    'failed':'运行失败',
    'client-pending':'Client 待激活',
    'running':'运行中',
    'removed':'已移除',
    'superseded':'已有更新',
})


class 运行行(组件):
    '一次激活结果。还在跑时给包的业务视图留座位'
    __样式表__=(*所有样式,*文字闪烁所有样式)
    必需份额=(
        'block','callId','清单','已加载','运行卡','活动运行','renderSlot',
    )
    __监听事件__=(清单变了,运行卡变了)
    需要页面能力=True

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只记份额与索引去重标记，渲染要用的都从份额算'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.已观察=None#上次交给索引的指针

    def 渲染(自身)->object:
        '准备中只画前缀，其余画卡片。读数、摘要与业务座位都按这一轮份额算'
        属性=自身.属性
        if 属性.get('phase')=='preparing':
            return 准备卡(属性.get('toolName'),'运行 Cordis 插件',样式模块)
        #先从份额算出读数、是否被后一次激活取代、要不要展示业务视图
        调用块=属性['block']
        已落定='kind' in 调用块
        原文=卡片工具.参数原文(调用块,已落定)
        参数=卡片工具.解析参数(原文)
        元=卡片工具.元对象(调用块)
        状态=卡片工具.调用状态(调用块)
        输出=卡片工具.结果文本(调用块) if 已落定 else None
        模式原文=None if 参数 is None else 卡片工具.串字段(参数,'mode')
        参数插件=None if 参数 is None else 卡片工具.串字段(参数,'pluginId')
        参数包=None if 参数 is None else 卡片工具.串字段(参数,'packageId')
        #元数据里的插件和包优先，空了才用参数
        if 元 is None:
            插件=参数插件
            包=参数包
        else:
            元插件=卡片工具.串字段(元,'pluginId')
            元包=卡片工具.串字段(元,'packageId')
            插件=参数插件 if 元插件 is None else 元插件
            包=参数包 if 元包 is None else 元包
        #只认 run 和 update
        if 模式原文=='run' or 模式原文=='update':
            模式=模式原文
        else:
            模式=None
        卡片=运行卡(
            插件,
            包,
            None if 元 is None else 卡片工具.串字段(元,'pluginRunId'),
            模式,
            调用块.get('seq') if 已落定 else None,
            输出,
            卡片工具.首行(输出) if 状态=='error' and 输出 is not None else None,
            状态,
        )
        清单快照=属性['清单'].读快照()
        已加载=属性['已加载'].读快照()
        最新=属性['运行卡'].读快照()
        活动表=属性['活动运行'].读快照()
        调用标识=属性['callId']
        键=None
        if (卡片.状态=='ok' and 卡片.插件标识 is not None
                and 卡片.包标识 is not None and 卡片.运行标识 is not None
                and 卡片.序号 is not None):
            键=卡片.插件标识+'.'+卡片.包标识
        自身.发布指针(键,调用标识,卡片,属性.get('onObserveRunCard'))
        行数据=自身.查行(清单快照,卡片.插件标识)
        指针=None if 键 is None or 键 not in 最新 else 最新[键]
        序号=卡片.序号 if 卡片.序号 is not None else -1
        被取代=指针 is not None and 指针.调用标识!=调用标识 and 指针.序号>=序号
        活动=自身.查活动(活动表,卡片.插件标识)
        尝试=自身.查尝试(卡片,行数据)
        等审批=自身.查等审批(卡片,尝试,活动)
        已移除=卡片.插件标识 is not None and 卡片.插件标识 in 清单快照.已移除
        读数=自身.算读数(卡片,行数据,已加载,已移除,被取代,等审批,尝试)
        标题='更新 Cordis 插件' if 卡片.模式=='update' else '运行 Cordis 插件'
        摘要=自身.算摘要(卡片,调用标识)
        摘要类='error' if 卡片.错误摘要 is not None else 'summary'
        说明=自身.算说明(读数,尝试)
        插件标识=None if 卡片.插件标识 is None else str(卡片.插件标识)
        包标识=None if 卡片.包标识 is None else str(卡片.包标识)
        激活标识=None if 卡片.运行标识 is None else str(卡片.运行标识)
        展示业务=(读数=='running' and 键 is not None and 卡片.插件标识 is not None
                  and 卡片.包标识 is not None and 卡片.运行标识 is not None)
        行子=[
            行图标座(代码图标),
            span({'data-dsh-css':样式模块,'class':'title'},标题),
            分隔点(样式模块),
            span({'data-dsh-css':样式模块,'class':摘要类},摘要),
            span({'data-dsh-css':样式模块,'class':'status'},读数文[读数]),
        ]
        子节点=[div({'data-dsh-css':样式模块,'class':'row'},*行子)]
        if 说明 is not None:
            子节点.append(div({'data-dsh-css':样式模块,'class':'message'},说明))
        if 展示业务:
            #业务视图的节点由子槽交回。没有包登记这个键时槽交回 None，回退就是卡上的输出
            座位=自身.属性['renderSlot'](业务视图槽,{
                'pluginId':卡片.插件标识,
                'packageId':卡片.包标识,
                'pluginRunId':卡片.运行标识,
            },{'entryKey':键})
            业务子=[]
            if 座位 is None:
                if 卡片.输出 is not None:
                    业务子.append(pre({'data-dsh-css':样式模块,'class':'output'},卡片.输出))
            else:
                业务子.append(座位)#桥按引用插入
            子节点.append(div({
                'data-dsh-css':样式模块,
                'class':'business',
                'data-cordis-business-view':键,
            },*业务子))
        elif 读数!='removed' and 读数!='superseded' and 卡片.输出 is not None:
            子节点.append(pre({'data-dsh-css':样式模块,'class':'output'},卡片.输出))
        #data 属性留给样式和检查，插件、包、运行都缺了就不写
        卡属性={
            'data-dsh-css':样式模块,
            'class':'card',
            'data-tool':'cordis_run',
            'data-state':卡片.状态,
            'data-cordis-status':读数,
        }
        if 插件标识 is not None:
            卡属性['data-cordis-plugin-id']=插件标识
        if 包标识 is not None:
            卡属性['data-cordis-package-id']=包标识
        if 激活标识 is not None:
            卡属性['data-cordis-run-id']=激活标识
        return div(卡属性,*子节点)

    def 发布指针(自身,键:str|None,调用标识:object,卡片:object,观察:可调用|None):
        '内容变了才把这张成功卡交给索引'
        标记=(键,调用标识,卡片.序号,卡片.运行标识,观察)
        可以=(键 is not None and 卡片.序号 is not None
              and 卡片.运行标识 is not None and callable(观察))
        if 可以 is not True:
            自身.已观察=None
            return
        if 标记==自身.已观察:
            return
        自身.已观察=标记
        观察(运行卡指针(键,调用标识,卡片.序号,卡片.运行标识))

    def 查行(自身,清单快照:object,插件标识:object)->object:
        '在清单里找这个插件的行'
        if 插件标识 is None:
            return None
        for 候选 in 清单快照.行列表:
            if 候选.插件标识==插件标识:
                return 候选
        return None

    def 查尝试(自身,卡片:object,行数据:object)->object:
        '同一次激活的最近运行'
        if 卡片.运行标识 is None or 行数据 is None:
            return None
        最近=行数据.最近运行
        if 最近 is not None and 最近.运行标识==卡片.运行标识:
            return 最近
        return None

    def 查活动(自身,活动表:object,插件标识:object)->object:
        '在活动表里找这个插件'
        if 插件标识 is None:
            return None
        for 候选 in 活动表:
            if 候选.插件标识==插件标识:
                return 候选
        return None

    def 查等审批(自身,卡片:object,尝试:object,活动:object)->bool:
        '这次激活或这个包的活动是否在等审批'
        if 尝试 is not None and 尝试.状态=='awaiting-approval':
            return True
        if 卡片.包标识 is None or 活动 is None:
            return False
        if 活动.阶段!='awaiting-approval':
            return False
        if 活动.包标识!=卡片.包标识:
            return False
        if 卡片.模式 is not None and 活动.模式!=卡片.模式:
            return False
        return True

    def 算读数(自身,卡片:object,行数据:object,已加载:object,已移除:bool,被取代:bool,等审批:bool,尝试:object)->str:
        '按移除、更新、审批、失败、可见状态的顺序取读数'
        if 已移除:
            return 'removed'
        if 被取代:
            return 'superseded'
        if 等审批:
            return 'awaiting-approval'
        if 尝试 is not None and 尝试.状态=='failed':
            return 'failed'
        if 行数据 is not None and 卡片.包标识 is not None:
            return 状态工具.可见状态(行数据,卡片.包标识,已加载)
        return 'idle'

    def 算摘要(自身,卡片:object,调用标识:object)->object:
        '错误摘要优先，其次插件与包'
        if 卡片.错误摘要 is not None:
            return 卡片.错误摘要
        if 卡片.插件标识 is None:
            return 调用标识
        if 卡片.包标识 is None:
            return 卡片.插件标识
        return 卡片.插件标识+' · '+卡片.包标识

    def 算说明(自身,读数:str,尝试:object)->str|None:
        '移除、更新和失败各有一次说明句，其余没有'
        if 读数=='removed':
            return '包已不存在'
        if 读数=='superseded':
            return '已有更新的运行卡片，请查看下方'
        if 读数=='failed' and 尝试 is not None and 尝试.错误消息 is not None:
            return 尝试.错误消息
        return None
