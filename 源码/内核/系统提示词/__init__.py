'''内核系统提示词：每次模型步骤前组装的提示词输入的注册表服务。

插件用原键字典交来登记描述，进门就换成 frozen 值对象；组装载荷仍按原键字典
交给瀑布与其他包。因此本包只在入口与出口各做一次转换，中间的收集、同名覆盖、
排序与插值都在值对象上做。拼好的提示文本是模型请求边界，一个字符都不改。
'''
from __future__ import annotations
lazy import re
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from ...基础设施.通用工具 import 是否有限数,紧凑json编码
lazy from ...工具.值 import 解析数据类,字段
lazy from ...模型后端.llm import 调用配置工具
lazy from ...依赖.cordis import 服务
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ..作用域 import (
    具名条目,
    匿名条目,
    作用域层集,
    作用域载体,
)
lazy from . import (异常,)
lazy from .异常 import 系统提示词错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
#导出这两个名字，是为了让预设替换同一段落，而不是再写一条人设
人设前缀段落名='deployment:persona-prefix'
人设后缀段落名='deployment:persona-suffix'

################################ 放置序号表 ################################
@数据类(frozen=True)
class 放置顺序表:
    '''中央放置序号表：键是其他包传入的稳定放置名，值是该段序号。

    放置顺序是拼装语义的一部分，所以做成不可变表；查不到的名字直接失败，不许落默认值
    '''
    条目:tuple

    @classmethod
    def 建表(类,序列表:tuple)->放置顺序表:
        '按给定的（放置名,序号）对建表，保持书写顺序'
        return 类(tuple(序列表))

    def 取序号(自身,放置名:str)->int:
        '解析一个放置名，未登记的名字抛 KeyError'
        for 名称,序号 in 自身.条目:
            if 名称==放置名:
                return 序号
        raise KeyError(放置名)

#两张中央表：其他包只按放置名查序号，不自己记数字
故障上报指引=(
    '系统功能出故障时按普通程序的方式处理，分两种情形。'
    '故障落在当前工作必须走的路径上，就报告用户并停下，等用户处置，'
    '不许绕过它、不许换别的做法硬撑下去，也不许把它当成功交出去。'
    '故障只在周边体系、不影响当前这项工作，就一边报告故障一边继续做完，'
    '报告里说清坏了什么、为什么这件事还能继续。'
)
段落顺序表=放置顺序表.建表((
    ('HARNESS_IDENTITY',-1000),
    ('DEPLOYMENT_PERSONA_PREFIX',0),
    ('BEHAVIOR_PROGRESS_UPDATES',100),
    ('BEHAVIOR_REPORT_MALFUNCTIONS',110),
    ('PLAN_POLICY',500),
    ('TEAM_POLICY',600),
    ('PTC_ONLY',800),
    ('FILE_REFERENCE',900),
    ('TOOL_BASH',1000),
    ('TOOL_PWSH',1010),
    ('TOOL_READ',1100),
    ('TOOL_WRITE',1200),
    ('TOOL_EDIT',1300),
    ('TOOL_GLOB',1400),
    ('TOOL_GREP',1500),
    ('TOOL_JOBS',1600),
    ('TOOL_PTY',1700),
    ('TOOL_WEB_SEARCH',2000),
    ('TOOL_WEB_FETCH',2100),
    ('TOOL_LSP',2200),
    ('TOOL_SESSION_QUERY',2300),
    ('TOOL_GOAL',2400),
    ('TOOL_SUBAGENT',2800),
    ('TOOL_REPORT',2900),
    ('TOOL_COMPUTER_USE',3000),
    ('MCP_SERVERS',3100),
    ('TOOLS_SDK',5000),
    ('DELIVERABLE_FILE_REFERENCES',9000),
    ('HARNESS_SOURCE',10000),
    ('WEB_SURFACE',10100),
    ('DEPLOYMENT_PERSONA_SUFFIX',10200),
))
#单槽人设就是前缀槽，别再写一份字面量
人设段落名=人设前缀段落名
人设顺序=段落顺序表.取序号('DEPLOYMENT_PERSONA_PREFIX')
上下文顺序表=放置顺序表.建表((
    ('WORKING_DIRECTORY',100),
    ('WORKSPACE_ROOT_LISTING',105),
    ('OTHER_DIRECTORIES',108),
    ('SANDBOX_POLICY',110),
    ('APPROVAL_POLICY',115),
    ('SUBAGENT_DELEGATION',120),
))
引用组规则=re.compile(r'^\{\{([^{}]*)\}\}',re.ASCII)#扫描位置上完整的 {{...}} 引用组
工具顺序其余='<unlisted-tools>'#toolOrder 给未列出工具保留的标记

################################ 登记值对象 ################################
class 提示词变量名工具:
    '花括号之间的变量名判定：小写字母开头，只含小写字母、数字与下划线'
    规则=re.compile(r'^[a-z][a-z0-9_]*\Z',re.ASCII)
    展示文本='/'+规则.pattern+'/'#诊断展示，按 /pattern/ 形态展示正则

    @staticmethod
    def 是否合法(变量名:object)->bool:
        '必须是字符串且整串匹配；非字符串直接判否'
        if not isinstance(变量名,str):
            return False
        return 提示词变量名工具.规则.fullmatch(变量名) is not None

@数据类(frozen=True)
class 工具顺序配置:
    '''toolOrder 配置：列出的工具名，以及其余项的插入位置。

    省略配置时 顺序名表 为 None，工具按名字字典序。校验分两处：名字重复与其余项
    标记在加载时查，已登记的工具名要等插件加载完，在组装时查
    '''
    顺序名表:tuple|None=None

    @classmethod
    def 从配置(类,配置顺序:object)->工具顺序配置:
        '校验配置形态并收成值对象；None 表示没配置'
        if 配置顺序 is None:
            return 类()
        见过的顺序名=[]
        for 顺序名 in 配置顺序:
            if 顺序名 in 见过的顺序名:
                raise 系统提示词错误('toolOrder 多次列出 "'+顺序名+'"')
            见过的顺序名.append(顺序名)
        if 工具顺序其余 not in 见过的顺序名:
            raise 系统提示词错误('toolOrder 必须包含 "'+工具顺序其余+'" 其余项（未列出的工具插在这里）')
        return 类(tuple(见过的顺序名))

    @staticmethod
    def 取工具名(工具:dict)->str:
        '工具模式里的名字，用作与区域无关的码元序排序键'
        return 工具['name']

    def 排序(自身,工具列表:list,登记过的工具名:object)->tuple:
        '应用配置顺序，未列出的工具按字典序插在其余项处；未知配置名失败'
        # 提供方不许占用其余项这个保留名
        for 工具 in 工具列表:
            if 工具['name']==工具顺序其余:
                raise 系统提示词错误('工具提供方返回了保留工具名 "'+工具顺序其余+'"（保留给 toolOrder 的其余项）')
        if 自身.顺序名表 is None:
            return tuple(sorted(工具列表,key=工具顺序配置.取工具名))

        # 配置里的名字必须已经登记；其余项处按字典序插入没点名的工具
        未知名=[]
        for 顺序名 in 自身.顺序名表:
            if 顺序名!=工具顺序其余 and 顺序名 not in 登记过的工具名:
                未知名.append(顺序名)
        if len(未知名)>0:
            登记名文本=', '.join(sorted(登记过的工具名)) or '（无）'
            raise 系统提示词错误('toolOrder 列出了未登记的工具 '+', '.join('"'+顺序名+'"' for 顺序名 in 未知名)+'；已知工具：'+登记名文本)
        其余=[]
        for 工具 in 工具列表:
            if 工具['name'] not in 自身.顺序名表:
                其余.append(工具)
        其余.sort(key=工具顺序配置.取工具名)
        结果=[]
        for 顺序名 in 自身.顺序名表:
            if 顺序名==工具顺序其余:
                结果.extend(其余)
            else:
                for 工具 in 工具列表:
                    if 工具['name']==顺序名:
                        结果.append(工具)
        return tuple(结果)

@解析数据类(错误=系统提示词错误)
class 已解析条目:
    '一段已解析的提示词段落或运行时上下文；带插值为假表示载荷里没有这个键'
    名称:str=字段(键名='name')
    文本:str=字段(键名='text')
    插值:bool|None=字段(键名='interpolate',默认值=None)
    带插值:bool=字段(默认值=False)

    @classmethod
    def 从条目(类,条目:dict)->已解析条目:
        '从组装载荷的一条收成值对象；插值键缺席时记下缺席'
        带插值='interpolate' in 条目
        return 类(条目['name'],条目['text'],条目['interpolate'] if 带插值 else None,带插值)

    def 转字典(自身)->dict:
        '按原键组回载荷；插值键缺席就不写这个键'
        结果={'name':自身.名称,'text':自身.文本}
        if 自身.带插值:
            结果['interpolate']=自身.插值
        return 结果

    def 求模型文本(自身,变量表:提示词变量表,种类:str)->str:
        '''模型看见的文本：声明不插值就按字面量，否则逐个解析 `{{变量}}` 引用。

        单独的 `{{` 后面没有任何 `}}` 当字面散文，替换值不再扫描；
        畸形、未知与没有值的引用都抛，并把诊断归属到本条目
        '''
        if 自身.插值 is False:
            return 自身.文本
        文本=自身.文本
        结果=''
        上次=0
        引用起点=文本.find('{{')
        while 引用起点>=0:
            匹配=引用组规则.match(文本[引用起点:])
            # 没有完整 }} 的 {{ 当字面；后面另有 }} 才算畸形引用
            if 匹配 is None:
                if 文本.find('}}',引用起点+2)>=0:
                    raise 系统提示词错误('提示词变量引用格式错误，位于 "'+文本[引用起点:引用起点+16]+'…"，在 '+种类+' "'+自身.名称+'" 中（引用必须是完整的简单 {{name}} 组）')
                结果+=文本[上次:引用起点+2]
                上次=引用起点+2
                引用起点=文本.find('{{',上次)
                continue
            变量名=匹配.group(0)[2:-2]#空名 {{}} 会落到下面的非法名
            if not 提示词变量名工具.是否合法(变量名):
                raise 系统提示词错误('提示词变量引用 "{{'+变量名+'}}" 格式错误，在 '+种类+' "'+自身.名称+'" 中（变量名须匹配 '+提示词变量名工具.展示文本+'）')
            结果+=文本[上次:引用起点]+变量表.求替换值(变量名,种类+' "'+自身.名称+'"')
            上次=引用起点+len(匹配.group(0))#替换值不再扫描
            引用起点=文本.find('{{',上次)
        return 结果+文本[上次:]

@数据类(frozen=True)
class 提示词变量表:
    '一次组装求值后的变量，按登记顺序保存；值为 None 表示已登记但本次没有值'
    条目:tuple

    @classmethod
    def 从字典(类,变量字典:dict)->提示词变量表:
        '把组装载荷里的变量表收成值对象'
        return 类(tuple(变量字典.items()))

    def 求替换值(自身,变量名:str,归属:str)->str:
        '''取一个被引用到的变量值。归属是诊断里的种类与条目名。

        未登记与已登记但本次无值都抛，两种诊断各自说清是哪一种
        '''
        for 名称,值 in 自身.条目:
            if 名称==变量名:
                if 值 is None:
                    raise 系统提示词错误('提示词变量 "{{'+变量名+'}}" 在本次组装中没有值（'+归属+'）')
                return 值
        已知名列表=[名称 for 名称,_值 in 自身.条目]
        已知=', '.join(已知名列表) if len(已知名列表)>0 else '（无）'
        raise 系统提示词错误('未知的提示词变量 "{{'+变量名+'}}"，在 '+归属+' 中；已登记变量：'+已知)

    def 转字典(自身)->dict:
        '写回组装载荷的变量表，键序仍是登记序'
        return dict(自身.条目)

@数据类(frozen=True)
class 已登记段落:
    '''一段登记的提示词：名字、中央序号、文本与两个开关。

    文本是字符串或 (上下文)->字符串 的提供方，只在本次登记有效时求值。
    带插值为假表示登记里没有 interpolate 这个键，组回载荷时也不写它
    '''
    名称:str
    顺序:int|float
    文本:object
    插值:bool|None=None
    带插值:bool=False
    完整:bool=False

    @classmethod
    def 从登记(类,名称:str,顺序:int|float,文本:object,
               插值:bool|None=None,完整:bool=False)->已登记段落:
        '校验一份登记并收成值对象；序号必须是有限数'
        if not 是否有限数(顺序):
            raise TypeError('提示词段落 "'+名称+'" 的 order 必须是有限数')
        return 类(名称,顺序,文本,插值,插值 is not None,完整)

    def 排序键(自身)->tuple:
        '按显式放置再按名确定性排序'
        return (自身.顺序,自身.名称)

    def 求原文(自身,上下文:dict)->str:
        '求值文本：静态字符串原样，提供方按本次组装上下文求值'
        if callable(自身.文本):
            return 自身.文本(上下文)
        return 自身.文本

    def 解析(自身,上下文:dict)->已解析条目:
        '把本段求值成已解析条目，带上是否插值的声明'
        return 已解析条目(自身.名称,自身.求原文(上下文),自身.插值,自身.带插值)

@数据类(frozen=True)
class 已登记上下文:
    '一段登记的运行时上下文；必需项在抑制运行时上下文时仍然保留'
    名称:str
    顺序:int|float
    文本:object
    插值:bool|None=None
    带插值:bool=False
    必需:bool=False

    @classmethod
    def 从登记(类,名称:str,顺序:int|float,文本:object,
               插值:bool|None=None,必需:bool=False)->已登记上下文:
        '校验一份登记并收成值对象；序号必须是有限数'
        if not 是否有限数(顺序):
            raise TypeError('提示词上下文 "'+名称+'" 的 order 必须是有限数')
        return 类(名称,顺序,文本,插值,插值 is not None,必需)

    def 排序键(自身)->int|float:
        '按登记顺序升序；同序保持登记先后'
        return 自身.顺序

    def 求原文(自身,上下文:dict)->str:
        '求值文本：静态字符串原样，提供方按本次组装上下文求值'
        if callable(自身.文本):
            return 自身.文本(上下文)
        return 自身.文本

    def 解析(自身,上下文:dict)->已解析条目:
        '把本项求值成已解析条目'
        return 已解析条目(自身.名称,自身.求原文(上下文),自身.插值,自身.带插值)

################################ 提示词层 ################################
class 提示词层:
    '一个全局或作用域层拥有的全部提示词登记'
    def __init__(自身,作用域:object):
        '创建一层；诊断文案针对其所有权作用域（全局为 None）'
        def 段落重复(段落名:str)->系统提示词错误:
            '段落重复名诊断'
            if 作用域 is None:
                return 系统提示词错误('提示词段落 "'+段落名+'" 已经登记（若要按智能体覆盖，请改经该智能体的 `agent.ctx` 登记）')
            return 系统提示词错误('提示词段落 "'+段落名+'" 已在此作用域登记')
        def 上下文重复(上下文名:str)->系统提示词错误:
            '上下文重复名诊断'
            if 作用域 is None:
                return 系统提示词错误('提示词上下文 "'+上下文名+'" 已经登记（若要按智能体覆盖，请改经该智能体的 `agent.ctx` 登记）')
            return 系统提示词错误('提示词上下文 "'+上下文名+'" 已在此作用域登记')
        def 变量重复(变量名:str)->系统提示词错误:
            '变量重复名诊断'
            if 作用域 is None:
                return 系统提示词错误('提示词变量 "'+变量名+'" 已经登记（若要按智能体给值，请改经该智能体的 `agent.ctx` 登记）')
            return 系统提示词错误('提示词变量 "'+变量名+'" 已在此作用域登记')
        自身.段落=具名条目(段落重复)
        自身.上下文表=具名条目(上下文重复)
        自身.运行时上下文抑制器=匿名条目()
        自身.工具提供方=匿名条目()
        自身.变量=具名条目(变量重复)

    @staticmethod
    def 取段落表(层:提示词层)->具名条目:
        '取出该层的段落登记表，供作用域合并'
        return 层.段落

    @staticmethod
    def 取上下文表(层:提示词层)->具名条目:
        '取出该层的上下文登记表，供作用域合并'
        return 层.上下文表

    def __bool__(自身)->bool:
        '本层是否还有任何提示词登记'
        return bool(自身.段落 or 自身.上下文表 or 自身.运行时上下文抑制器 or 自身.工具提供方 or 自身.变量)

################################ 注册表服务 ################################
class 系统提示词配置(BaseModel):
    '内建段落的开关与人设文本。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    含身份:bool=Field(True,alias='includeHarnessIdentity',description='是否带 harness 身份开场')
    含运行时上下文:bool=Field(True,alias='includeRuntimeContext',description='是否带运行时上下文')
    人设前缀:str=Field('',alias='personaPrefix',description='人设前缀段落的文本')
    人设后缀:str=Field('',alias='personaSuffix',description='人设后缀段落的文本')
    工具顺序:tuple[str,...]|None=Field(None,alias='toolOrder',description='工具名的排列顺序，必须含其余项标记')


class 系统提示词(服务):
    '每次模型步骤前组装的提示词输入的注册表服务（ctx 键：`systemPrompt`）'
    配置=系统提示词配置

    def __init__(自身,ctx:上下文,配置:系统提示词配置):
        """构造服务并登记内建段落。
        harness 拥有的开场独立于所选循环插件"""
        # 先挂上服务名和工具顺序，提供方一变就广播
        super().__init__(ctx,'systemPrompt')#服务名是 Cordis 键，保持字面量
        自身.工具顺序=工具顺序配置.从配置(配置.工具顺序)
        def 发出变更():
            '任一提示词提供方变更时发出；本注册表通知不过滤，因为全局变更影响每个作用域'
            自身.ctx.广播('system-prompt/change')
        自身.层集=作用域层集(提示词层,发出变更)

        # 身份、人设前缀、人设后缀三条内建段落。缺省按默认值补上
        if 配置.含身份:
            自身.段落('harness:identity',自身.获取段落顺序('HARNESS_IDENTITY'),
                '你是由 DeepSeek Harness 驱动的 AI 智能体。')
        自身.段落(人设前缀段落名,自身.获取段落顺序('DEPLOYMENT_PERSONA_PREFIX'),配置.人设前缀)
        自身.段落(人设后缀段落名,自身.获取段落顺序('DEPLOYMENT_PERSONA_SUFFIX'),配置.人设后缀)
        #故障上报是行为约束，不随身份开关消失，所以单独无条件登记
        自身.段落('behavior:report-malfunctions',
            自身.获取段落顺序('BEHAVIOR_REPORT_MALFUNCTIONS'),故障上报指引)

        # 配置关掉运行时上下文时，在这一层挂一条抑制
        if not 配置.含运行时上下文:
            自身.抑制运行时上下文()

    def 段落(自身,名称:str,顺序:int|float,文本:object,
             插值:bool|None=None,完整:bool=False)->可调用:
        """在调用上下文的作用域登记一段有序提示词。
        作用域段落遮蔽同名全局段落；同一层内重复与非有限顺序会抛。
        登记与拆除发出 `system-prompt/change`。
        返回精确 Cordis effect 拆除器"""
        段落=已登记段落.从登记(名称,顺序,文本,插值,完整)
        def 插入(当前层:提示词层)->可调用:
            '插入本段落到该层具名表'
            return 当前层.段落.插入(段落.名称,段落)
        #登记必须挂在调用方纤程上：段落提供方是调用方的闭包，会读调用方的依赖服务；
        #挂在 systemPrompt 自己的纤程上会让段落比插件活得久，插件卸载后组装仍去读它，撞上快照已清
        return 自身.层集.副作用(自身.所属上下文,插入,{'标签':'systemPrompt.section()'})

    def 获取段落顺序(自身,段落键:str)->int:
        '解析仓库提示词段落的中央放置序号'
        return 段落顺序表.取序号(段落键)

    def 获取上下文顺序(自身,上下文键:str)->int:
        '解析仓库运行时上下文的中央放置序号'
        return 上下文顺序表.取序号(上下文键)

    def 上下文(自身,名称:str,顺序:int|float,文本:object,
              插值:bool|None=None,必需:bool=False)->可调用:
        """在调用上下文的作用域登记有序动态上下文。
        作用域条目遮蔽同名全局条目。
        返回精确 Cordis effect 拆除器"""
        上下文=已登记上下文.从登记(名称,顺序,文本,插值,必需)
        def 插入(当前层:提示词层)->可调用:
            '插入本上下文到该层具名表'
            return 当前层.上下文表.插入(上下文.名称,上下文)
        #同 段落()：登记挂调用方纤程，条目提供方是调用方的闭包
        return 自身.层集.副作用(自身.所属上下文,插入,{'标签':'systemPrompt.context()'})

    def 抑制运行时上下文(自身)->可调用:
        """在调用上下文的作用域抑制可选动态运行时上下文贡献，不改拥有或强制那些事实的服务。
        多个抑制器保持独立可拆除。
        返回精确 Cordis effect 拆除器"""
        def 追加(当前层:提示词层)->可调用:
            '追加一条独立可拆除的抑制标记'
            return 当前层.运行时上下文抑制器.追加(True)
        return 自身.层集.副作用(自身.所属上下文,追加,{'标签':'systemPrompt.suppressRuntimeContext()'})

    def 工具(自身,提供方:可调用)->可调用:
        """在调用上下文的作用域登记一个工具模式提供方。
        全局与匹配的作用域提供方都贡献；返回保留的其余项名会使组装失败。
        返回精确 Cordis effect 拆除器"""
        def 追加(当前层:提示词层)->可调用:
            '追加本工具模式提供方'
            return 当前层.工具提供方.追加(提供方)
        #同 段落()：提供方是调用方的闭包，会读调用方的依赖服务
        return 自身.层集.副作用(自身.所属上下文,追加,{'标签':'systemPrompt.tools()'})

    def 变量(自身,变量名:str,提供方:可调用)->可调用:
        """在调用上下文的作用域登记一个提示词变量。
        作用域值遮蔽全局；非法或重复名会抛。
        提供方可返回 None（对齐 undefined），但渲染引用该值的段落随后失败。
        返回精确 Cordis effect 拆除器"""
        if not 提示词变量名工具.是否合法(变量名):
            raise 系统提示词错误('非法的提示词变量名 "'+变量名+'"（必须匹配 '+提示词变量名工具.展示文本+'）')
        def 插入(当前层:提示词层)->可调用:
            '插入本变量提供方到该层具名表'
            return 当前层.变量.插入(变量名,提供方)
        return 自身.层集.副作用(自身.所属上下文,插入,{'标签':'systemPrompt.variable()'})

    def 是否抑制运行时上下文(自身,作用域:object)->bool:
        '全局或作用域链上是否有一条运行时上下文抑制器'
        if bool(自身.层集.全局.运行时上下文抑制器):
            return True
        for 当前层 in 自身.层集.链上层(作用域):
            if 当前层.运行时上下文抑制器:
                return True
        return False

    def 刷新上下文(自身,组装:dict,上下文:dict|None=None)->dict:
        """为请求准入刷新已接受的已登记运行时事实。
        只由组装瀑布加入的上下文保留已接受值。当前抑制去掉可选上下文，缺失的必需登记按注册表顺序补回。
        段落、工具与插值变量保留已接受组装"""
        if 上下文 is None:
            上下文={}
        作用域=上下文['scope'] if 'scope' in 上下文 else None
        提供方表=自身.层集.合并(作用域,提示词层.取上下文表)
        已抑制=自身.是否抑制运行时上下文(作用域)
        待补=list(提供方表.values())

        # 已接受列表里：抑制时丢掉可选项；没有登记的保留瀑布给的那一份原值
        上下文列表=[]
        for 先前条目 in 组装['contexts']:
            提供方=提供方表.get(先前条目['name'])
            待补=[登记 for 登记 in 待补 if 登记.名称!=先前条目['name']]
            if 已抑制 and (提供方 is None or not 提供方.必需):
                continue
            if 提供方 is None:
                上下文列表.append(先前条目)
            else:
                上下文列表.append(提供方.解析(上下文).转字典())

        # 缺席的必需项按 order 插回，不附在末尾
        for 登记 in 待补:
            if not 登记.必需:
                continue
            插入下标=len(上下文列表)
            下标=0
            for 条目 in 上下文列表:
                下一=提供方表.get(条目['name'])
                if 下一 is not None and 下一.顺序>登记.顺序:
                    插入下标=下标
                    break
                下标+=1
            上下文列表.insert(插入下标,登记.解析(上下文).转字典())
        结果=dict(组装)
        结果['contexts']=上下文列表
        return 结果

    def 组装(自身,上下文:dict|None=None)->dict:
        """组装全局与作用域提供方，脱离工具参数，应用规范排序，再执行组装瀑布。
        作用域段落与变量遮蔽全局。
        返回的瀑布值是权威的，除了有效完整段落之后被还原成唯一提示词段落；活动抑制器只保留必需上下文"""
        if 上下文 is None:
            上下文={}
        作用域=上下文['scope'] if 'scope' in 上下文 else None
        作用域层列表=自身.层集.链上层(作用域)
        运行时上下文已抑制=自身.是否抑制运行时上下文(作用域)

        # 变量先取全局。链从远到近，所以最近的作用域覆盖同名，位置留在首次登记处
        变量条目={}
        for 变量名,提供方 in 自身.层集.全局.变量.items():
            变量条目[变量名]=提供方(上下文)
        for 当前层 in 作用域层列表:
            for 变量名,提供方 in 当前层.变量.items():
                变量条目[变量名]=提供方(上下文)
        变量表=提示词变量表.从字典(变量条目)

        段落按名=自身.层集.合并(作用域,提示词层.取段落表)
        上下文按名=自身.层集.合并(作用域,提示词层.取上下文表)

        # 快照工具提供方。参数在这里克隆，避免和注册表共用一份
        提供方列表=list(自身.层集.全局.工具提供方)
        for 当前层 in 作用域层列表:
            提供方列表.extend(当前层.工具提供方)
        收集=[]
        登记过的工具名=[]
        for 提供方 in 提供方列表:
            提供结果=提供方(上下文)
            模式列表=[]
            for 工具 in 提供结果['schemas']:
                模式={'name':工具['name'],'description':工具['description'],'parameters':调用配置工具.结构化克隆(工具['parameters'])}
                if 工具.get('deferLoading') is True:
                    模式['deferLoading']=True
                模式列表.append(模式)
            限制前的名称=提供结果['knownNames'] if 'knownNames' in 提供结果 else None
            if 限制前的名称 is None:
                限制前的名称=[]
                for 工具 in 模式列表:
                    限制前的名称.append(工具['name'])
            收集.extend(模式列表)
            for 已知工具名 in 限制前的名称:
                if 已知工具名 not in 登记过的工具名:
                    登记过的工具名.append(已知工具名)
        登记过的工具名=tuple(登记过的工具名)

        # 多于一个 complete 段落就失败。文本在进瀑布前求值
        段落定义=sorted(段落按名.values(),key=已登记段落.排序键)
        完整定义=[]
        for 段落 in 段落定义:
            if 段落.完整:
                完整定义.append(段落)
        if len(完整定义)>1:
            raise 系统提示词错误('有多个完整提示词段落同时生效：'+', '.join(紧凑json编码(段落.名称) for 段落 in 完整定义))
        完整段落=None
        段落列表=[]
        for 段落 in 段落定义:
            条目=段落.解析(上下文)
            if 段落.完整:
                完整段落=条目
            段落列表.append(条目.转字典())
        上下文列表=[]
        for 登记 in sorted(上下文按名.values(),key=已登记上下文.排序键):
            if 运行时上下文已抑制 and not 登记.必需:
                continue
            上下文列表.append(登记.解析(上下文).转字典())
        组装结果={
            'sections':段落列表,
            'contexts':上下文列表,
            'tools':list(自身.工具顺序.排序(收集,登记过的工具名)),
            'variables':变量表.转字典(),
        }
        def 内建(*_位置参数:object)->dict:
            '瀑布内建：交回本轮从登记表建出的组装'
            return 组装结果
        瀑布结果=自身.ctx.链式拦截(作用域载体.为目标构建(自身,作用域),'system-prompt/assemble',组装结果,上下文,内建)

        # 瀑布之后把完整段落还原成唯一一段，并丢掉可选上下文
        if 完整段落 is None and not 运行时上下文已抑制:
            return 瀑布结果
        结果=dict(瀑布结果)
        if 完整段落 is not None:
            结果['sections']=[完整段落.转字典()]
        if 运行时上下文已抑制:
            必需名=tuple(登记.名称 for 登记 in 上下文按名.values() if 登记.必需)
            结果['contexts']=[上下文档 for 上下文档 in 瀑布结果['contexts'] if 上下文档['name'] in 必需名]
        return 结果

################################ 模型文本渲染 ################################
class 提示词渲染工具:
    '把组装快照渲染成模型文本：段落拼接、上下文归属与上下文快照文本'

    @staticmethod
    def 渲染提示词(组装:dict)->str:
        """插值严格 `{{variable}}` 引用，丢掉空段落，其余用空行拼接。
        畸形、未知或未定义引用会抛；单独的 `{{` 后面没有任何 `}}` 是字面散文，替换值不再扫描。
        全部段落为空时返回空串"""
        变量表=提示词变量表.从字典(组装['variables'])
        文本列表=[]
        for 段落条目 in 组装['sections']:
            文本=已解析条目.从条目(段落条目).求模型文本(变量表,'section')
            if len(文本)>0:
                文本列表.append(文本)
        return '\n\n'.join(文本列表)

    @staticmethod
    def 渲染上下文章节(组装:dict)->list:
        """同一份快照，保留为组装它的具名贡献。
        展示快照的消费方用它们把各部分归属到贡献子系统，而不再切开已拼接散文"""
        变量表=提示词变量表.从字典(组装['variables'])
        结果=[]
        for 上下文块 in 组装['contexts']:
            条目=已解析条目.从条目(上下文块)
            文本=条目.求模型文本(变量表,'context')
            if len(文本)>0:
                结果.append({'name':条目.名称,'text':文本})
        return 结果

    @staticmethod
    def 拼接上下文章节(段落列表:list)->str:
        """已渲染段落列表的面向模型快照文本。
        也需要段落的调用方渲染一次再在此拼接，因此一次请求不会把每个上下文插值两遍。
        无正文时返回空串"""
        正文='\n\n'.join(段落条目['text'] for 段落条目 in 段落列表)
        if len(正文)==0:
            return ''
        return '当前运行时上下文。此快照取代更早的运行时上下文快照。\n\n'+正文

# system-prompt/assemble 是瀑布：作用域监听器只收到该作用域的组装，返回值权威。完整段落在瀑布之后还原
# system-prompt/change 在任一提供方变更时发出，不过滤

__all__=(
    '人设前缀段落名','人设后缀段落名','人设段落名','人设顺序','工具顺序其余',
    '提示词渲染工具',
    '系统提示词',
)#仅中文公开名；Cordis 槽 Config/default 另见类与模块尾

系统提示词.Config=系统提示词.配置#Cordis Config 槽
default=系统提示词#Cordis 默认导出槽
