'事件详情侧栏：题名、标签条与正文。正文里的 Markdown 与 JSON 树由渲染器安放'
from dataclasses import dataclass as 数据类
from pywebbridge.元素 import aside,button,div,dl,dt,dd,p,pre,span
from ...ui_基础界面组件 import Json树
from ...ui_基础界面组件 import Markdown文本
from ...ui_渲染器 import 收集节点
from ..节点定义.代码程序 import 代码程序
from ..支撑.轨迹记录 import 轨迹记录身份,格式化已用秒数
from .轨迹表工具 import (
    段落标签,状态标签,详情标签,记录状态,格式化时长毫秒,种类名,种类类,
    请求标签,请求错误说明,文标签,请求身份,
)
from .样式_轨迹表 import 样式模块

__all__=['账本态','详情规格','读详情','详情侧栏','计算详情正文声明']


class 账本态:
    '''账本的选中与详情标签。选中与请求只由调用方改，行与详情都按它刷新。'''
    def __init__(自身):
        '还没有选中，也没有详情'
        自身.选中身份=None
        自身.选中请求=None
        自身.活动标签='overview'
        自身.标签历史=['overview']

    def 清选中(自身):
        '关掉详情'
        自身.选中身份=None
        自身.选中请求=None

    def 打开记录(自身,记录):
        '选中一条账本记录，并挑最近用过的标签'
        标签=详情标签(记录)
        可用=set(项['id'] for 项 in 标签)
        最近=None
        for 名 in reversed(自身.标签历史):
            if 名 in 可用:
                最近=名
                break
        自身.选中请求=None
        自身.选中身份=轨迹记录身份(记录['cell'])
        自身.活动标签=最近 or (标签[0]['id'] if len(标签)>0 else 'overview')

    def 打开请求(自身,请求):
        '选中一次请求检查'
        自身.选中身份=None
        自身.选中请求={'identity':请求身份(请求)}

    def 切标签(自身,标识):
        '换详情标签，记进历史'
        if 标识 in 自身.标签历史:
            自身.标签历史.remove(标识)
        自身.标签历史.append(标识)
        自身.活动标签=标识


@数据类(frozen=True)
class 详情规格:
    '详情侧栏这一轮的内容。正文为 None 时静态体已经画全'
    题子: tuple
    页签: tuple
    静态体: tuple
    正文: object


class 详情页签钮(button):
    '详情侧栏的一个标签页。每份标签各一个'
    def __init__(自身,文字,当前,激活):
        super().__init__({
            'type':'button',
            'role':'tab',
            'class':'detailTab detailTabActive' if 当前 else 'detailTab',
            'data-dsh-css':样式模块,
            'aria-selected':'true' if 当前 else 'false',
            '被点击时':激活,
        },文字)


class 概述项(div):
    '概述里的一行：名称与取值。出错时取值标红'
    def __init__(自身,名称,取值,错误):
        答属性={}
        if 错误:
            答属性={'class':'error','data-dsh-css':样式模块}
        super().__init__({},dt({},名称),dd(答属性,'' if 取值 is None else str(取值)))


class 概述表(dl):
    '把概述行收成一张定义列表'
    def __init__(自身,项表):
        super().__init__({'class':'overview','data-dsh-css':样式模块},*项表)


class 原文块(pre):
    '原样文本块'
    def __init__(自身,原文):
        super().__init__({'class':'jsonPayload','data-dsh-css':样式模块},原文)


class 空内容段(p):
    '没有内容时的一句说明'
    def __init__(自身,说明):
        super().__init__({'class':'noPayload','data-dsh-css':样式模块},说明)


def 加概述项(表,名称,取值,错误):
    '概述里的一行'
    表.append(概述项(名称,取值,错误))


def 请求概述(请求):
    '一次请求的概述行'
    表=[]
    加概述项(表,'状态',状态标签(请求.get('status') or 'complete'),请求.get('status')=='error')
    if 请求.get('purpose')=='compaction':
        加概述项(表,'用途','压缩',False)
    if 请求.get('provider') is not None:
        加概述项(表,'提供方',str(请求.get('provider')),False)
    if 请求.get('model') is not None:
        加概述项(表,'模型',str(请求.get('model')),False)
    if 请求.get('error') is not None:
        错误题='上次尝试错误' if 请求.get('status')!='error' and 请求.get('retry') is not None else '错误'
        加概述项(表,错误题,请求错误说明(请求) or '',请求.get('status')=='error')
    if 请求.get('retry') is not None:
        if 请求.get('maxRetries') is None:
            重试文=str(请求.get('retry'))
        else:
            重试文=str(请求.get('retry'))+'/'+str(请求.get('maxRetries'))
        加概述项(表,'重试',重试文,False)
    if 请求.get('retryDelayMs') is not None:
        加概述项(表,'重试延迟',格式化时长毫秒(请求['retryDelayMs']),False)
    return 概述表(表)


def 记录概述(选中):
    '一条账本记录的概述行'
    表=[]
    格=选中['cell']
    加概述项(表,'状态',状态标签(记录状态(选中)),格.get('isError'))
    if 格.get('kind')=='message':
        加概述项(表,'Token','—' if 格.get('output') is None else str(格.get('output'))+' tok',False)
    if 格.get('kind') in ('user','context','compacted','tool','subtool'):
        加概述项(表,'时长',格式化已用秒数(格.get('timeSeconds')),False)
    return 概述表(表)


def 记录正文(态,选中):
    '记录的正文：概述标签带一段 Markdown，其余标签按类别给原文或 Markdown'
    #概述标签先放状态行，有原文再交给 Markdown
    格=选中['cell']
    if 态.活动标签=='overview':
        原文=格.get('outputDetail') or 格.get('inputDetail') or 格.get('text') or ''
        静态=[记录概述(选中)]
        if 原文:
            return 静态,('markdown',原文)
        return 静态,None

    #预览和系统提示走 Markdown，原始与来源各自一块
    if 态.活动标签 in ('rendered','system-prompt'):
        原文=格.get('systemPromptDetail') or 格.get('outputDetail') or 格.get('inputDetail') or ''
        if 原文=='' and 态.活动标签=='system-prompt':
            return [空内容段('本次请求没有系统提示词')],None
        return [],('markdown',原文)
    if 态.活动标签=='raw':
        原文=格.get('systemPromptDetail') or 格.get('outputDetail') or 格.get('inputDetail') or ''
        return [原文块(原文)],None
    if 态.活动标签=='source':
        来源=格.get('messageSource')
        if 来源 is None:
            return [空内容段('未记录来源')],None
        return [],('json',{'data':来源 if isinstance(来源,dict) else {'value':来源},'label':'消息来源 JSON','class':'jsonPayload'})

    #参数、结果和结构没有原文时改放空说明
    if 态.活动标签 in ('input','output','schema'):
        原文=格.get('schemaDetail')
        空文='结构不可用' if not 原文 else None
        if 态.活动标签=='input':
            程序=代码程序(格)
            原文=None if 程序 is None else 程序.get('source')
            if 原文 is None:
                原文=格.get('inputDetail')
            空文=None if 原文 else '未捕获参数'
        elif 态.活动标签=='output':
            原文=格.get('outputDetail')
            空文=None if 原文 else '未捕获结果'
        if 空文 is not None:
            return [空内容段(空文)],None
        return [原文块(原文)],None

    #计时标签把时长和助手指标收成概述表
    if 态.活动标签=='timing':
        表=[]
        加概述项(表,'时长',格式化已用秒数(格.get('timeSeconds')),False)
        指标=格.get('assistantMetrics')
        if isinstance(指标,dict):
            if not 指标.get('timingRecorded'):
                总='未记录'
            elif 指标.get('stepStartTime') is None:
                总='步骤开始时间不可用'
            elif 指标.get('completedTime') is None:
                总='等待中'
            else:
                总=格式化时长毫秒(max(0,指标['completedTime']-指标['stepStartTime']))
            加概述项(表,'总时长',总,False)
        return [概述表(表)],None
    return [],None


def 请求正文(态,请求):
    '请求的正文：概述带请求行，选项标签带一份 JSON'
    if 态.活动标签=='overview':
        return [请求概述(请求)],None
    if 态.活动标签=='options':
        if 请求.get('requestConfig') is None:
            return [空内容段('未记录选项')],None
        return [],('json',{'data':请求['requestConfig'],'label':'请求选项 JSON','class':'jsonPayload'})
    return [],None


def 读正文(态,选中,请求):
    '正文的静态部分与要由渲染器安放的那一块。空正文为 None'
    if 请求 is not None:
        return 请求正文(态,请求)
    if 选中 is not None:
        return 记录正文(态,选中)
    return (),None


def 读详情(态,选中,请求,刷新):
    '详情侧栏这一轮的内容。题名、标签条与正文都按选中与标签算'
    题子=[]
    if 请求 is not None:
        if 请求.get('purpose')=='compaction':
            处文='压缩 · '+段落标签(请求.get('turn'))
        else:
            处文=段落标签(请求.get('turn'))
        题子=[
            span({'class':'requestDetailsName','data-dsh-css':样式模块},'请求 #'+str(请求.get('number') or '—')),
            span({'class':'detailsLocation','data-dsh-css':样式模块},处文),
        ]
    elif 选中 is not None:
        if 选中['cell'].get('kind')=='compacted':
            处文=段落标签(选中.get('turn'))
        else:
            处文=段落标签(选中.get('turn'))+' · '+(选中.get('group') or '')
        题子=[
            span({'class':'kindTag '+种类类.get(选中['cell'].get('kind'),''),'data-dsh-css':样式模块},种类名.get(选中['cell'].get('kind'),'')),
            span({'class':'detailsLocation','data-dsh-css':样式模块},处文),
        ]
    标签=请求标签 if 请求 is not None else (详情标签(选中) if 选中 is not None else [])
    if 请求 is not None and 请求.get('requestConfig') is None:
        标签=[项 for 项 in 标签 if 项['id']!='options']
    页签=[]
    for 项 in 标签:
        def 激活(_事件,标识=项['id']):
            '切换详情标签'
            态.切标签(标识)
            刷新()
        页签.append(详情页签钮(项['label'],态.活动标签==项['id'],激活))
    静态体,正文=读正文(态,选中,请求)
    return 详情规格(题子=tuple(题子),页签=tuple(页签),静态体=tuple(静态体),正文=正文)


def 详情标识(态):
    '详情正文这份子组件的标识。选中与标签一变就换一份实例'
    if 态.选中请求 is not None:
        主体='请求:'+str(态.选中请求.get('identity'))
    elif 态.选中身份 is not None:
        主体='记录:'+str(态.选中身份)
    else:
        return None
    return 主体+':'+态.活动标签


def 计算详情正文声明(态,选中,请求):
    '正文要的子组件。换一处选中或标签就换一份实例'
    标识=详情标识(态)
    if 标识 is None:
        return ()
    静态体,正文=读正文(态,选中,请求)
    if 正文 is None:
        return ()
    if 正文[0]=='markdown':
        return ((标识,Markdown文本,{'text':正文[1],'labels':文标签}),)
    return ((标识,Json树,正文[1]),)


class 详情侧栏(aside):
    '事件详情侧栏：题名与关闭钮、标签条、正文'

    def __init__(自身,状态,选中,请求,属性,取坑,刷新):
        规格=读详情(状态,选中,请求,刷新)

        def 关闭(事件=None):
            '清掉检查器选中'
            状态.清选中()
            if callable(属性.get('onClearSelection')):
                属性['onClearSelection']()
            刷新()

        体子=list(规格.静态体)
        if 规格.正文 is not None:
            体子.extend(收集节点(取坑(详情标识(状态))))
        super().__init__(
            {'class':'details','data-dsh-css':样式模块,'aria-label':'事件详情'},
            div({'class':'detailsHeader','data-dsh-css':样式模块},
                div({'class':'detailsTitle','data-dsh-css':样式模块},*规格.题子),
                button({
                    'type':'button',
                    'class':'close',
                    'data-dsh-css':样式模块,
                    'aria-label':'关闭详情',
                    '被点击时':关闭,
                },'×'),
            ),
            div({'class':'detailTabs','data-dsh-css':样式模块,'role':'tablist','aria-label':'事件详情'},*规格.页签),
            div({'class':'detailBody','data-dsh-css':样式模块,'role':'tabpanel','id':'trajectory-detail-panel'},*体子),
        )
