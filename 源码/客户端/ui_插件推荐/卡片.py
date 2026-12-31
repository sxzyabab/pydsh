'enable_official_plugin 的正文：目录文本、详情、选择和结果'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,footer,header,p,span,strong
lazy from ..ui_基础界面组件 import 按钮,按钮所有样式 as 按钮样式表
lazy from ..ui_基础界面组件 import 组件
lazy from .样式_卡片 import 样式模块,所有样式 as 卡片样式表

__all__=['插件卡片正文','样式模块','所有样式','目录变了']
所有样式=(*卡片样式表,*按钮样式表)
目录变了='plugin-recommendations/changed'#目录存储换值后广播
开放阶段=('failed','unconfirmed')#这两个阶段还要给用户再点一次的机会
编号={'n':0}


class 状态句(p):
    '卡片里的一句状态。失败与查询错误用 alert'
    def __init__(自身,文本:str,角色:str):
        super().__init__({'class':'status','data-dsh-css':样式模块,'role':角色},文本)


class 插件卡片正文(组件):
    '目录标题和描述、用户的选择，以及这次的结果'
    __样式表__=所有样式
    __监听事件__=(目录变了,)

    def __init__(自身,属性:object=None,**关键字参数:object):
        '只存份额与查询状态。首查在这里：本实例还没登记事件，写目录广播叫不回自己'
        合并=dict(属性) if isinstance(属性,dict) else {}
        合并.update(关键字参数)
        super().__init__(合并)
        自身.目录存储=自身.属性['目录存储']#正文更新会整份换属性，存储留一份在实例上
        自身.查找=None
        自身.丢失=False
        自身.尝试=0
        自身.查询标记=None
        自身.待定=None
        自身.错误=None
        编号['n']=编号['n']+1
        自身.描述标识='plugin-card-desc-'+str(编号['n'])
        自身.确保查询()

    def 插件名(自身)->str|None:
        '提案详情里的包名。不合法就是 None'
        提案=自身.属性.get('proposal')
        if not isinstance(提案,dict):
            return None
        详情值=提案.get('details')
        if not isinstance(详情值,dict) or not isinstance(详情值.get('name'),str):
            return None
        return 详情值['name']

    def 确保查询(自身):
        '同一插件、会话、调用、阶段和尝试只查一次'
        # 标记没变就不再查
        插件包名=自身.插件名()
        if 插件包名 is None:
            return
        提案=自身.属性.get('proposal')
        决定=自身.属性.get('decision')
        阶段=None if not isinstance(决定,dict) else 决定.get('phase')
        标记=(插件包名,自身.属性.get('sessionId'),None if not isinstance(提案,dict) else 提案.get('callId'),阶段,自身.尝试)
        if 自身.查询标记==标记:
            return
        自身.查询标记=标记#先写标记：写目录会同步广播，重入那一轮在这里直接返回
        描述=自身.属性.get('describe')
        if not callable(描述):
            return
        try:
            描述结果=描述(自身.属性.get('sessionId'),提案.get('callId'))
        except Exception as 查询异常:#查询失败只让这张卡片转成查询问题，不牵连别的卡片
            查询异常=None
            if 自身.查询标记==标记:
                自身.丢失=True
                自身.查找=None
            return
        if 自身.查询标记!=标记:
            return
        # 可用结果先落本地再写目录
        if isinstance(描述结果,dict) and 描述结果.get('status')=='available':
            自身.丢失=False
            自身.查找=描述结果
            目录仓=自身.目录存储#先落本地再写目录：写目录会广播，重入那一轮才看到同一份结果
            快照=dict(目录仓.读快照())
            快照[插件包名]=描述结果
            目录仓.设(快照)
        elif 描述结果 is None:
            自身.丢失=True
            自身.查找=None
        else:
            自身.丢失=False
            自身.查找=描述结果

    def 点击_重试按钮(自身,事件:object=None):
        '丢掉这一次的查找，再查一次'
        自身.查找=None
        自身.丢失=False
        自身.尝试=自身.尝试+1
        自身.查询标记=None
        自身.确保查询()
        自身.刷新()

    def 点击_详情按钮(自身,事件:object=None):
        '打开详情，不启用'
        插件包名=自身.插件名()
        打开=自身.属性.get('openDetails')
        if 插件包名 is not None and callable(打开):
            打开(插件包名)

    def 执行动词(自身,动词:str):
        '操作可能已经写上。回复丢失仍可再试'
        自身.待定=动词
        自身.错误=None
        try:
            结果=自身.属性['act'](动词)
            if 结果 is None:
                自身.错误='无法确认操作结果，请刷新后重试。'
            elif isinstance(结果,dict) and 结果.get('status') in ('refused','unconfirmed'):
                原因=结果.get('reason')
                if 原因=='unknown':
                    自身.错误='找不到这条推荐，请重新打开会话。'
                elif 原因=='access-denied':
                    自身.错误='没有修改此配置的权限。'
                elif 原因=='not-live-root':
                    自身.错误='请在原会话中操作这条推荐。'
                elif 原因=='closing':
                    自身.错误='服务正在重载，请稍后重试。'
                else:
                    自身.错误='这个插件当前无法启用，请在插件页检查。'
        except Exception as 查询异常:#连接断了也只知道回执没回来
            查询异常=None
            自身.错误='无法确认操作结果，请刷新后重试。'
        自身.待定=None
        自身.尝试=自身.尝试+1#阶段没变而插件换了，重试要再查一次
        自身.确保查询()
        自身.刷新()

    def 点击_动作按钮(自身,动词:str)->可调用:
        '按钮点击入口'

        def 点击_动作项(事件:object=None):
            '跑这一动词'
            自身.执行动词(动词)

        return 点击_动作项

    def 渲染(自身)->object:
        '名不合法时只留框架给的那几行。查询回来前用占位行'
        # 名不合法时只留摘要
        属性=自身.属性
        插件包名=自身.插件名()
        摘要=属性.get('summary') or []
        体子=list(摘要)
        if 插件包名 is None:
            return div({'data-dsh-css':样式模块},
                div({'class':'body','data-dsh-css':样式模块},*体子))
        当前,加载中=自身.取当前(插件包名)
        可用=当前 if isinstance(当前,dict) and 当前.get('status')=='available' else None
        决定=属性.get('decision') if isinstance(属性.get('decision'),dict) else None
        结果值={} if 决定 is None else 决定.get('data')
        if not isinstance(结果值,dict):
            数据={}
        elif 'application' in 结果值 and 结果值['application'] is not None and 结果值['application']!='restart-required':
            数据={}
        elif 'errorCode' in 结果值 and 结果值['errorCode'] is not None and not isinstance(结果值['errorCode'],str):
            数据={}
        else:
            数据=结果值
        阶段=None if 决定 is None else 决定.get('phase')
        已结算=阶段 is not None and 阶段 not in 开放阶段
        已开启=isinstance(可用,dict) and 可用.get('enabled') is True
        提供=not 已结算 and not 已开启
        可启用=提供 and (可用 is not None or 加载中)
        处理中=自身.待定 is not None
        # 详情、阶段句、查询问题和动作
        体子.append(自身.计算详情(可用,加载中,属性))
        体子.extend(自身.计算阶段句(已开启,阶段,数据))
        if not 已结算 and not 加载中 and 可用 is None:
            if 自身.丢失 or 当前 is None:
                体子.append(状态句('无法读取插件信息，请重试。','alert'))
            elif isinstance(当前,dict) and 当前.get('reason')=='unavailable':
                体子.append(状态句('这个插件当前无法启用，请在插件页检查。','alert'))
        if 提供 and 自身.错误 is not None:
            体子.append(状态句(自身.错误,'alert'))
        if 提供:
            体子.append(自身.计算动作区(处理中,加载中,可用 is None and not 已结算,可启用,阶段))
        # 头是推荐插件，查询中标成忙碌
        体属性={'class':'body','data-dsh-css':样式模块}
        if 加载中:
            体属性['aria-busy']='true'
        return div({'data-dsh-css':样式模块},
            header(
                {'class':'header','data-dsh-css':样式模块},
                '推荐插件',
                span({'class':'badge','data-dsh-css':样式模块},'官方'),
            ),
            div(体属性,*体子),
        )

    def 计算阶段句(自身,已开启:bool,阶段:object,数据:dict)->list:
        '这一轮阶段对应的那一两句'
        if 已开启 and 阶段 is None:
            return [状态句('已在插件页开启，可查看详情了解运行状态','status')]
        if 阶段=='dismissed':
            return [状态句('已忽略','status')]
        if 阶段=='replaced':
            return [状态句('已替换','status')]
        if 阶段=='enabled':
            if 数据.get('application')=='restart-required':
                return [状态句('已保存，重启 DSH 后生效','status')]
            return [状态句('已启用','status')]
        if 阶段=='unconfirmed':
            return [状态句('无法确认插件是否已启用，可重试确认。','status')]
        if 阶段=='failed':
            if 数据.get('errorCode')=='incompatible-version':
                return [状态句('插件与当前 DSH 版本不兼容，请更新 DSH 后重试。','alert')]
            if isinstance(数据.get('errorCode'),str):
                return [状态句('无法启用插件，请打开详情检查错误后重试。','alert')]
            return [状态句('启用失败。可重试或在插件页检查。','alert')]
        return []

    def 取当前(自身,插件包名:str)->tuple:
        '这一轮的目录文本，以及是否还在等第一次查询'
        目录快照=自身.目录存储.读快照()
        缓存=目录快照.get(插件包名) if isinstance(目录快照,dict) else None
        if 自身.丢失 or (isinstance(自身.查找,dict) and 自身.查找.get('status')=='refused'):
            当前=None if 自身.丢失 else 自身.查找
        else:
            当前=缓存 if 缓存 is not None else 自身.查找
        return 当前,当前 is None and not 自身.丢失

    def 计算详情(自身,可用:dict|None,加载中:bool,属性:dict)->object:
        '标题与描述就是打开详情页的入口。查询回来前描述位留占位条'
        提案=属性.get('proposal') if isinstance(属性.get('proposal'),dict) else {}
        原标题=提案.get('title') if 可用 is None else 可用.get('title')
        标题='' if 原标题 is None else str(原标题)
        详情属性={
            'type':'button',
            'class':'details',
            'data-dsh-css':样式模块,
            'aria-label':'查看详情：'+标题,
            '被点击时':自身.点击_详情按钮,
        }
        if 可用 is not None:
            详情属性['aria-describedby']=自身.描述标识
        子=[strong({'class':'title','data-dsh-css':样式模块},标题)]
        if 加载中 or 可用 is not None:
            if 可用 is None:
                描述子=span({'class':'placeholder','data-dsh-css':样式模块})
            else:
                原描述=可用.get('description')
                描述子='' if 原描述 is None else str(原描述)
            子.append(span({
                'id':自身.描述标识,
                'class':'description',
                'data-dsh-css':样式模块,
            },描述子))
        return button(详情属性,*子)

    def 计算动作区(自身,处理中:bool,加载中:bool,查询有问题:bool,可启用:bool,阶段:object)->object:
        '范围说明与重试、暂不需要、启用三颗按钮'
        动作子=[]
        if 查询有问题:
            动作子.append(按钮('重试',变体='ghost',尺寸='sm',禁用=处理中,按下=自身.点击_重试按钮))
        动作子.append(按钮('正在处理…' if 自身.待定=='dismiss' else '暂不需要',
            变体='ghost',尺寸='sm',禁用=处理中 or 加载中,按下=自身.点击_动作按钮('dismiss')))
        if 可启用:
            if 自身.待定=='enable':
                启用文字='正在处理…'
            elif 阶段 is None:
                启用文字='启用'
            else:
                启用文字='重试启用'
            动作子.append(按钮(启用文字,变体='primary',尺寸='sm',
                禁用=处理中 or 加载中,按下=自身.点击_动作按钮('enable')))
        return footer(
            {'class':'footer','data-dsh-css':样式模块},
            span({'class':'scope','data-dsh-css':样式模块},'启用后可在所有会话中使用'),
            div({'class':'actions','data-dsh-css':样式模块},*动作子),
        )
