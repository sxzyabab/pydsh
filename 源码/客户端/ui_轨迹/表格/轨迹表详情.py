'事件详情侧栏：题名、标签条与正文。正文里的 Markdown 与 JSON 树由渲染器安放'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass
lazy from pywebbridge.元素 import aside,button,div,dl,dt,dd,p,pre,span
lazy from ...ui_基础界面组件 import Json树
lazy from ...ui_基础界面组件 import Markdown文本
lazy from ...ui_渲染器 import 页面节点工具
lazy from ..节点定义.代码程序 import 代码程序
lazy from ..支撑.轨迹记录 import 账本种类名,账本种类类,概述行,时长格式,账本记录,请求行
lazy from .轨迹表工具 import 记录说明,请求标签,文标签,详情标签项
lazy from .样式_轨迹表 import 样式模块

__all__=['账本态','详情规格','详情构造','详情侧栏']


class 账本态:
    '账本的选中与详情标签。选中与请求只由调用方改，行与详情都按它刷新'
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

    def 打开记录(自身,记录:账本记录):
        '选中一条账本记录，并挑最近用过的标签'
        标签=记录说明.详情标签(记录.格)
        可用=set(项.标识 for 项 in 标签)
        最近=None
        for 名 in reversed(自身.标签历史):
            if 名 in 可用:
                最近=名
                break
        自身.选中请求=None
        自身.选中身份=记录.格.记录身份()
        自身.活动标签=最近 or (标签[0].标识 if len(标签)>0 else 'overview')

    def 打开请求(自身,请求:请求行):
        '选中一次请求检查'
        自身.选中身份=None
        自身.选中请求=请求

    def 切标签(自身,标识:str):
        '换详情标签，记进历史'
        if 标识 in 自身.标签历史:
            自身.标签历史.remove(标识)
        自身.标签历史.append(标识)
        自身.活动标签=标识


@dataclass(frozen=True)
class 详情规格:
    '详情侧栏这一轮的内容。正文为 None 时静态体已经画全'
    题子:tuple
    页签:tuple
    静态体:tuple
    正文:object


class 详情页签按钮(button):
    '详情侧栏的一个标签页。每份标签各一个'
    def __init__(自身,文字:str,当前:bool,激活:可调用):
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
    def __init__(自身,名称:str,取值:object,错误:bool):
        答属性={'class':'error','data-dsh-css':样式模块} if 错误 else {}
        super().__init__({},dt({},名称),dd(答属性,'' if 取值 is None else str(取值)))


class 概述表(dl):
    '把概述行收成一张定义列表'
    def __init__(自身,项列:tuple):
        super().__init__({'class':'overview','data-dsh-css':样式模块},*项列)


class 原文块(pre):
    '原样文本块'
    def __init__(自身,原文:str):
        super().__init__({'class':'jsonPayload','data-dsh-css':样式模块},原文)


class 空内容段(p):
    '没有内容时的一句说明'
    def __init__(自身,说明:str):
        super().__init__({'class':'noPayload','data-dsh-css':样式模块},说明)


class 详情构造:
    '把选中、请求与当前标签算成侧栏这一轮的内容'
    @staticmethod
    def 概述表(行列表:tuple|list)->概述表:
        '概述行收成一张定义列表'
        return 概述表(tuple(概述项(行.名称,行.取值,行.错误) for 行 in 行列表))

    @staticmethod
    def 记录正文(态:账本态,记录:账本记录)->tuple:
        '记录的正文：概述标签带一段 Markdown，其余标签按类别给原文或 Markdown'
        格=记录.格

        #概述标签先放状态行，有原文再交给 Markdown
        if 态.活动标签=='overview':
            原文=格.输出详情 or 格.输入详情 or 格.文本 or ''
            静态=(详情构造.概述表(格.概述行()),)
            if 原文:
                return 静态,('markdown',原文)
            return 静态,None

        #预览和系统提示走 Markdown，原始与来源各自一块
        if 态.活动标签 in ('rendered','system-prompt'):
            原文=格.系统提示详情 or 格.输出详情 or 格.输入详情 or ''
            if 原文=='' and 态.活动标签=='system-prompt':
                return (空内容段('本次请求没有系统提示词'),),None
            return (),('markdown',原文)
        if 态.活动标签=='raw':
            原文=格.系统提示详情 or 格.输出详情 or 格.输入详情 or ''
            return (原文块(原文),),None
        if 态.活动标签=='source':
            来源=格.消息来源
            if 来源 is None:
                return (空内容段('未记录来源'),),None
            数据=来源 if isinstance(来源,dict) else {'value':来源}
            return (),('json',{'data':数据,'label':'消息来源 JSON','class':'jsonPayload'})

        #参数、结果和结构没有原文时改放空说明
        if 态.活动标签 in ('input','output','schema'):
            原文=格.结构详情
            空文='结构不可用' if not 原文 else None
            if 态.活动标签=='input':
                程序=代码程序.从格(格)
                原文=None if 程序 is None else 程序.源码
                if 原文 is None:
                    原文=格.输入详情
                空文=None if 原文 else '未捕获参数'
            elif 态.活动标签=='output':
                原文=格.输出详情
                空文=None if 原文 else '未捕获结果'
            if 空文 is not None:
                return (空内容段(空文),),None
            return (原文块(原文),),None

        #计时标签把时长和助手指标收成概述表
        if 态.活动标签=='timing':
            行=[概述行('时长',时长格式.秒(格.时间秒),False)]
            if 格.指标 is not None:
                行.append(概述行('总时长',格.指标.总时长标签(),False))
            return (详情构造.概述表(行),),None
        return (),None

    @staticmethod
    def 请求正文(态:账本态,请求:请求行)->tuple:
        '请求的正文：概述带请求行，选项标签带一份 JSON'
        if 态.活动标签=='overview':
            return (详情构造.概述表(请求.概述行()),),None
        if 态.活动标签=='options':
            if 请求.请求选项 is None:
                return (空内容段('未记录选项'),),None
            return (),('json',{'data':请求.请求选项,'label':'请求选项 JSON','class':'jsonPayload'})
        return (),None

    @staticmethod
    def 正文(态:账本态,选中:账本记录|None,请求:请求行|None)->tuple:
        '正文的静态部分与要由渲染器安放的那一块。空正文为 None'
        if 请求 is not None:
            return 详情构造.请求正文(态,请求)
        if 选中 is not None:
            return 详情构造.记录正文(态,选中)
        return (),None

    @staticmethod
    def 段落标签(回合:object)->str:
        '轮次或轮间'
        if 回合 is None:
            return '轮次之间'
        return '第 '+str(回合)+' 轮'

    @staticmethod
    def 标识(态:账本态)->str|None:
        '详情正文这份子组件的标识。选中与标签一变就换一份实例'
        if 态.选中请求 is not None:
            主体='请求:'+str(态.选中请求.身份)
        elif 态.选中身份 is not None:
            主体='记录:'+str(态.选中身份)
        else:
            return None
        return 主体+':'+态.活动标签

    @staticmethod
    def 读(态:账本态,选中:账本记录|None,请求:请求行|None,刷新:可调用)->详情规格:
        '详情侧栏这一轮的内容。题名、标签条与正文都按选中与标签算'
        题子=[]
        if 请求 is not None:
            if 请求.是否压缩:
                处文='压缩 · '+详情构造.段落标签(请求.回合)
            else:
                处文=详情构造.段落标签(请求.回合)
            题子=[
                span({'class':'requestDetailsName','data-dsh-css':样式模块},'请求 #'+str(请求.编号 or '—')),
                span({'class':'detailsLocation','data-dsh-css':样式模块},处文),
            ]
        elif 选中 is not None:
            格=选中.格
            处文=详情构造.段落标签(选中.回合)
            if 格.种类!='compacted':
                处文=处文+' · '+(选中.组名 or '')
            题子=[
                span({
                    'class':'kindTag '+(账本种类类.get(格.种类) or ''),
                    'data-dsh-css':样式模块,
                },账本种类名.get(格.种类,'')),
                span({'class':'detailsLocation','data-dsh-css':样式模块},处文),
            ]
        标签=请求标签 if 请求 is not None else (记录说明.详情标签(选中.格) if 选中 is not None else ())
        if 请求 is not None and 请求.请求选项 is None:
            标签=tuple(项 for 项 in 标签 if 项.标识!='options')
        页签=tuple(
            详情页签按钮(项.名称,态.活动标签==项.标识,详情构造.激活处理(态,项,刷新))
            for 项 in 标签
        )
        静态体,正文=详情构造.正文(态,选中,请求)
        return 详情规格(题子=tuple(题子),页签=页签,静态体=tuple(静态体),正文=正文)

    @staticmethod
    def 激活处理(态:账本态,项:详情标签项,刷新:可调用)->可调用:
        '切换详情标签'
        def 激活(_事件:object):
            '标签被点中'
            态.切标签(项.标识)
            刷新()
        return 激活

    @staticmethod
    def 正文声明(态:账本态,选中:账本记录|None,请求:请求行|None)->tuple:
        '正文要的子组件。换一处选中或标签就换一份实例'
        标识=详情构造.标识(态)
        if 标识 is None:
            return ()
        静态体,正文=详情构造.正文(态,选中,请求)
        if 正文 is None:
            return ()
        if 正文[0]=='markdown':
            return ((标识,Markdown文本,{'text':正文[1],'labels':文标签}),)
        return ((标识,Json树,正文[1]),)


class 详情侧栏(aside):
    '事件详情侧栏：题名与关闭钮、标签条、正文'
    def __init__(自身,状态:账本态,选中:账本记录|None,请求:请求行|None,属性:dict,取坑:可调用,刷新:可调用):
        规格=详情构造.读(状态,选中,请求,刷新)
        体子=list(规格.静态体)
        if 规格.正文 is not None:
            体子.extend(页面节点工具.收集节点(取坑(详情构造.标识(状态))))
        super().__init__(
            {'class':'details','data-dsh-css':样式模块,'aria-label':'事件详情'},
            div({'class':'detailsHeader','data-dsh-css':样式模块},
                div({'class':'detailsTitle','data-dsh-css':样式模块},*规格.题子),
                button({
                    'type':'button',
                    'class':'close',
                    'data-dsh-css':样式模块,
                    'aria-label':'关闭详情',
                    '被点击时':详情侧栏.关闭处理(状态,属性,刷新),
                },'×'),
            ),
            div({'class':'detailTabs','data-dsh-css':样式模块,'role':'tablist','aria-label':'事件详情'},*规格.页签),
            div({'class':'detailBody','data-dsh-css':样式模块,'role':'tabpanel','id':'trajectory-detail-panel'},*体子),
        )

    @staticmethod
    def 关闭处理(状态:账本态,属性:dict,刷新:可调用)->可调用:
        '清掉检查器选中'
        def 关闭(事件:object=None):
            '关闭钮被点中'
            状态.清选中()
            if callable(属性.get('onClearSelection')):
                属性['onClearSelection']()
            刷新()
        return 关闭
