import re
from dataclasses import dataclass as 数据类
from types import MappingProxyType#用来冻住中央顺序表
from ...基础设施.通用工具 import 是否有限数
from ...基础设施.通用工具 import 紧凑json编码
from ...依赖.工具 import 克隆
from ...依赖.cordis import 服务
from ...依赖.schemastery import 布尔字段,字符串字段,列表字段
from ..作用域 import (
    具名条目,
    匿名条目,
    作用域层集,
    作用域目标,
)
from . import (异常,)
from .异常 import 系统提示词错误
#导出这两个名字，是为了让预设替换同一段落，而不是再写一条人设
人设前缀段落名='deployment:persona-prefix'
人设后缀段落名='deployment:persona-suffix'
段落顺序表=MappingProxyType({
    'HARNESS_IDENTITY':-1000,
    'DEPLOYMENT_PERSONA_PREFIX':0,
    'PLAN_POLICY':500,
    'TEAM_POLICY':600,
    'PTC_ONLY':800,
    'FILE_REFERENCE':900,
    'TOOL_BASH':1000,
    'TOOL_PWSH':1010,
    'TOOL_READ':1100,
    'TOOL_WRITE':1200,
    'TOOL_EDIT':1300,
    'TOOL_GLOB':1400,
    'TOOL_GREP':1500,
    'TOOL_JOBS':1600,
    'TOOL_PTY':1700,
    'TOOL_WEB_SEARCH':2000,
    'TOOL_WEB_FETCH':2100,
    'TOOL_LSP':2200,
    'TOOL_SESSION_QUERY':2300,
    'TOOL_GOAL':2400,
    'TOOL_WORKFLOW':2600,
    'TOOL_RALPH':2700,
    'TOOL_SUBAGENT':2800,
    'TOOL_REPORT':2900,
    'TOOL_COMPUTER_USE':3000,
    'MCP_SERVERS':3100,
    'TOOLS_SDK':5000,
    'DELIVERABLE_FILE_REFERENCES':9000,
    'STRUCTURED_OUTPUT':9900,
    'HARNESS_SOURCE':10000,
    'WEB_SURFACE':10100,
    'DEPLOYMENT_PERSONA_SUFFIX':10200,
})
#单槽人设就是前缀槽，别再写一份字面量
人设段落名=人设前缀段落名
人设顺序=段落顺序表['DEPLOYMENT_PERSONA_PREFIX']
上下文顺序表=MappingProxyType({
    'WORKING_DIRECTORY':100,
    'SANDBOX_POLICY':110,
    'APPROVAL_POLICY':115,
    'SUBAGENT_DELEGATION':120,
})
变量名规则=re.compile(r'^[a-z][a-z0-9_]*\Z',re.ASCII)#花括号之间的合法变量名
引用组规则=re.compile(r'^\{\{([^{}]*)\}\}',re.ASCII)#扫描位置上完整的 {{...}} 引用组
变量名规则文本='/'+变量名规则.pattern+'/'#诊断展示，按 /pattern/ 形态展示正则
工具顺序其余='<unlisted-tools>'#toolOrder 给未列出工具保留的标记

def 是否合法变量名(变量名):
    '对齐 /^[a-z][a-z0-9_]*$/.test：必须是字符串且整串匹配'
    if not isinstance(变量名,str):
        return False
    return 变量名规则.fullmatch(变量名) is not None

def 段落排序键(段落条目):
    '按显式放置再按名确定性排序'
    return (段落条目['order'],段落条目['name'])

def 工具名(工具):
    '取出工具名，供与区域无关的字典序（码元）排序'
    return 工具['name']

def 条目顺序(条目):
    '取出登记顺序，供升序稳定排序'
    return 条目['order']

def 校验工具顺序(工具顺序):
    """校验重复名与必需的其余项标记。
    已登记名更后在组装时检查，因为插件尚未加载"""
    if 工具顺序 is None:
        return None
    见过的顺序名=set()
    for 顺序名 in 工具顺序:
        if 顺序名 in 见过的顺序名:
            raise 系统提示词错误('toolOrder 多次列出 "'+顺序名+'"')
        见过的顺序名.add(顺序名)
    if 工具顺序其余 not in 见过的顺序名:
        raise 系统提示词错误('toolOrder 必须包含 "'+工具顺序其余+'" 其余项（未列出的工具插在这里）')
    return 工具顺序

def 排序工具(工具列表,工具顺序,登记过的工具名):
    """应用配置的工具顺序，把未列出工具按字典序插在其余项。
    未知配置名失败；已知但被限制的名可以缺席"""
    # 提供方不许占用其余项这个保留名
    占用=None
    for 工具 in 工具列表:
        if 工具['name']==工具顺序其余:
            占用=工具
            break
    if 占用 is not None:
        raise 系统提示词错误('工具提供方返回了保留工具名 "'+工具顺序其余+'"（保留给 toolOrder 的其余项）')
    if 工具顺序 is None:
        工具列表.sort(key=工具名)
        return 工具列表

    # 配置里的名字必须已经登记；其余项处按字典序插入没点名的工具
    未知名=[]
    for 顺序名 in 工具顺序:
        if 顺序名!=工具顺序其余 and 顺序名 not in 登记过的工具名:
            未知名.append(顺序名)
    if len(未知名)>0:
        登记名文本=', '.join(sorted(登记过的工具名)) or '（无）'
        raise 系统提示词错误('toolOrder 列出了未登记的工具 '+', '.join('"'+顺序名+'"' for 顺序名 in 未知名)+'；已知工具：'+登记名文本)
    配置中的工具名=set(工具顺序)
    其余=[]
    for 工具 in 工具列表:
        if 工具['name'] not in 配置中的工具名:
            其余.append(工具)
    其余.sort(key=工具名)
    结果=[]
    for 顺序名 in 工具顺序:
        if 顺序名==工具顺序其余:
            结果.extend(其余)
        else:
            for 工具 in 工具列表:
                if 工具['name']==顺序名:
                    结果.append(工具)
    return 结果

def 渲染提示词(组装):
    """插值严格 `{{variable}}` 引用，丢掉空段落，其余用空行拼接。
    畸形、未知或未定义引用会抛；单独的 `{{` 后面没有任何 `}}` 是字面散文，替换值不再扫描。
    全部段落为空时返回空串"""
    文本列表=[]
    for 段落条目 in 组装['sections']:
        if 'interpolate' in 段落条目 and 段落条目['interpolate'] is False:
            文本=段落条目['text']
        else:
            文本=插值(段落条目,组装['variables'],'section')
        if len(文本)>0:
            文本列表.append(文本)
    return '\n\n'.join(文本列表)

def 渲染上下文章节(组装):
    """同一份快照，保留为组装它的具名贡献。
    展示快照的消费方用它们把各部分归属到贡献子系统，而不再切开已拼接散文"""
    结果=[]
    for 上下文块 in 组装['contexts']:
        if 'interpolate' in 上下文块 and 上下文块['interpolate'] is False:
            文本=上下文块['text']
        else:
            文本=插值(上下文块,组装['variables'],'context')
        if len(文本)>0:
            结果.append({'name':上下文块['name'],'text':文本})
    return 结果

def 任意层抑制(层集,作用域):
    '全局或作用域链上是否有一条运行时上下文抑制器'
    if bool(层集.全局.运行时上下文抑制器):
        return True
    for 当前层 in 层集.链上层(作用域):
        if 当前层.运行时上下文抑制器:
            return True
    return False

def 拼接上下文章节(段落列表):
    """已渲染段落列表的面向模型快照文本。
    也需要段落的调用方渲染一次再在此拼接，因此一次请求不会把每个上下文插值两遍。
    无正文时返回空串"""
    正文='\n\n'.join(段落条目['text'] for 段落条目 in 段落列表)
    if len(正文)==0:
        return ''
    return '当前运行时上下文。此快照取代更早的运行时上下文快照。\n\n'+正文

@数据类(frozen=True)
class 解析条目:
    '已解析的段落或运行时上下文。带插值为假时组回的字典不含 interpolate'
    名称:object
    文本:object
    插值:object=None
    带插值:bool=False

    def 组字典(自身):
        '放进组装结果前按原键组回。插值键缺席则不写'
        结果={'name':自身.名称,'text':自身.文本}
        if 自身.带插值:
            结果['interpolate']=自身.插值
        return 结果

def 解析上下文(条目,上下文):
    '解析一条已经登记的运行时事实，不组装段落或工具'
    文本值=条目['text']
    if callable(文本值):
        文本值=文本值(上下文)
    带插值='interpolate' in 条目
    return 解析条目(
        条目['name'],文本值,
        条目['interpolate'] if 带插值 else None,带插值,
    ).组字典()

def 插值(输入,变量表,种类):
    """插值一段或一条上下文，并把诊断归属到其拥有输入。
    未登记名按自有键查找（对齐 Object.hasOwn），不经原型链"""
    文本=输入['text']
    结果=''
    上次=0
    引用起点=文本.find('{{')
    while 引用起点>=0:
        匹配=引用组规则.match(文本[引用起点:])
        # 没有完整 }} 的 {{ 当字面；后面另有 }} 才算畸形引用
        if 匹配 is None:
            if 文本.find('}}',引用起点+2)>=0:
                raise 系统提示词错误('提示词变量引用格式错误，位于 "'+文本[引用起点:引用起点+16]+'…"，在 '+种类+' "'+输入['name']+'" 中（引用必须是完整的简单 {{name}} 组）')
            结果+=文本[上次:引用起点+2]
            上次=引用起点+2
            引用起点=文本.find('{{',上次)
            continue
        变量名=匹配.group(0)[2:-2]#空名 {{}} 会落到下面的非法名
        if not 是否合法变量名(变量名):
            raise 系统提示词错误('提示词变量引用 "{{'+变量名+'}}" 格式错误，在 '+种类+' "'+输入['name']+'" 中（变量名须匹配 '+变量名规则文本+'）')
        if 变量名 not in 变量表:
            登记过的变量名=list(变量表.keys())
            已知=', '.join(登记过的变量名) if len(登记过的变量名)>0 else '（无）'
            raise 系统提示词错误('未知的提示词变量 "{{'+变量名+'}}"，在 '+种类+' "'+输入['name']+'" 中；已登记变量：'+已知)
        替换值=变量表[变量名]
        if 替换值 is None:
            raise 系统提示词错误('提示词变量 "{{'+变量名+'}}" 在本次组装中没有值（'+种类+' "'+输入['name']+'"）')
        结果+=文本[上次:引用起点]+替换值
        上次=引用起点+len(匹配.group(0))#替换值不再扫描
        引用起点=文本.find('{{',上次)
    return 结果+文本[上次:]

class 提示词层:
    '一个全局或作用域层拥有的全部提示词登记'
    def __init__(自身,作用域):
        '创建一层；诊断文案针对其所有权作用域（全局为 None）'
        def 段落重复(段落名):
            '段落重复名诊断'
            if 作用域 is None:
                return 系统提示词错误('提示词段落 "'+段落名+'" 已经登记（若要按智能体覆盖，请改经该智能体的 `agent.ctx` 登记）')
            return 系统提示词错误('提示词段落 "'+段落名+'" 已在此作用域登记')
        def 上下文重复(上下文名):
            '上下文重复名诊断'
            if 作用域 is None:
                return 系统提示词错误('提示词上下文 "'+上下文名+'" 已经登记（若要按智能体覆盖，请改经该智能体的 `agent.ctx` 登记）')
            return 系统提示词错误('提示词上下文 "'+上下文名+'" 已在此作用域登记')
        def 变量重复(变量名):
            '变量重复名诊断'
            if 作用域 is None:
                return 系统提示词错误('提示词变量 "'+变量名+'" 已经登记（若要按智能体给值，请改经该智能体的 `agent.ctx` 登记）')
            return 系统提示词错误('提示词变量 "'+变量名+'" 已在此作用域登记')
        自身.段落=具名条目(段落重复)
        自身.上下文表=具名条目(上下文重复)
        自身.运行时上下文抑制器=匿名条目()
        自身.工具提供方=匿名条目()
        自身.变量=具名条目(变量重复)

    def __bool__(自身):
        '本层是否还有任何提示词登记'
        return bool(自身.段落 or 自身.上下文表 or 自身.运行时上下文抑制器 or 自身.工具提供方 or 自身.变量)

class 系统提示词(服务):
    '每次模型步骤前组装的提示词输入的注册表服务（ctx 键：`systemPrompt`）'
    配置={
        'includeHarnessIdentity':布尔字段(默认值=True),
        'includeRuntimeContext':布尔字段(默认值=True),
        'personaPrefix':字符串字段(默认值=''),
        'personaSuffix':字符串字段(默认值=''),
        'toolOrder':列表字段(字符串字段(),默认值=None),#省略与空数组不同：空数组缺 rest 标记，加载时就要失败
    }

    def __init__(自身,ctx,配置):
        """构造服务并登记内建段落。
        harness 拥有的开场独立于所选循环插件"""
        # 先挂上服务名和工具顺序，提供方一变就广播
        super().__init__(ctx,'systemPrompt')#服务名是 Cordis 键，保持字面量
        自身.工具顺序=校验工具顺序(配置['toolOrder'] if 'toolOrder' in 配置 else None)
        def 发出变更():
            '任一提示词提供方变更时发出；本注册表通知不过滤，因为全局变更影响每个作用域'
            自身.ctx.广播('system-prompt/change')
        自身.层集=作用域层集(提示词层,发出变更)

        # 身份、人设前缀、人设后缀三条内建段落。缺省按默认值补上
        含身份=配置['includeHarnessIdentity'] if 'includeHarnessIdentity' in 配置 else None
        if 含身份 is None:
            含身份=True
        if 含身份:
            自身.段落({
                'name':'harness:identity',
                'order':自身.获取段落顺序('HARNESS_IDENTITY'),
                'text':'你是由 DeepSeek Harness 驱动的 AI 智能体。',
            })
        人设前缀=配置['personaPrefix'] if 'personaPrefix' in 配置 else None
        if 人设前缀 is None:
            人设前缀=''
        自身.段落({
            'name':人设前缀段落名,
            'order':自身.获取段落顺序('DEPLOYMENT_PERSONA_PREFIX'),
            'text':人设前缀,
        })
        人设后缀=配置['personaSuffix'] if 'personaSuffix' in 配置 else None
        if 人设后缀 is None:
            人设后缀=''
        自身.段落({
            'name':人设后缀段落名,
            'order':自身.获取段落顺序('DEPLOYMENT_PERSONA_SUFFIX'),
            'text':人设后缀,
        })

        # 配置关掉运行时上下文时，在这一层挂一条抑制
        含运行时=配置['includeRuntimeContext'] if 'includeRuntimeContext' in 配置 else None
        if 含运行时 is None:
            含运行时=True
        if not 含运行时:
            自身.抑制运行时上下文()

    def 段落(自身,段落):
        """在调用上下文的作用域登记一段有序提示词。
        作用域段落遮蔽同名全局段落；同一层内重复与非有限顺序会抛。
        登记与拆除发出 `system-prompt/change`。
        返回精确 Cordis effect 拆除器"""
        if not 是否有限数(段落['order']):
            raise TypeError('提示词段落 "'+段落['name']+'" 的 order 必须是有限数')
        def 插入(当前层):
            '插入本段落到该层具名表'
            return 当前层.段落.插入(段落['name'],段落)
        return 自身.层集.副作用(自身.ctx,插入,{'标签':'systemPrompt.section()'})

    def 获取段落顺序(自身,段落键):
        '解析仓库提示词段落的中央放置序号'
        return 段落顺序表[段落键]

    def 获取上下文顺序(自身,上下文键):
        '解析仓库运行时上下文的中央放置序号'
        return 上下文顺序表[上下文键]

    def 上下文(自身,上下文块):
        """在调用上下文的作用域登记有序动态上下文。
        作用域条目遮蔽同名全局条目。
        返回精确 Cordis effect 拆除器"""
        if not 是否有限数(上下文块['order']):
            raise TypeError('提示词上下文 "'+上下文块['name']+'" 的 order 必须是有限数')
        def 插入(当前层):
            '插入本上下文到该层具名表'
            return 当前层.上下文表.插入(上下文块['name'],上下文块)
        return 自身.层集.副作用(自身.ctx,插入,{'标签':'systemPrompt.context()'})

    def 抑制运行时上下文(自身):
        """在调用上下文的作用域抑制可选动态运行时上下文贡献，不改拥有或强制那些事实的服务。
        多个抑制器保持独立可拆除。
        返回精确 Cordis effect 拆除器"""
        def 追加(当前层):
            '追加一条独立可拆除的抑制标记'
            return 当前层.运行时上下文抑制器.追加(True)
        return 自身.层集.副作用(自身.ctx,追加,{'标签':'systemPrompt.suppressRuntimeContext()'})

    def 工具(自身,提供方):
        """在调用上下文的作用域登记一个工具模式提供方。
        全局与匹配的作用域提供方都贡献；返回保留的其余项名会使组装失败。
        返回精确 Cordis effect 拆除器"""
        def 追加(当前层):
            '追加本工具模式提供方'
            return 当前层.工具提供方.追加(提供方)
        return 自身.层集.副作用(自身.ctx,追加,{'标签':'systemPrompt.tools()'})

    def 变量(自身,变量名,提供方):
        """在调用上下文的作用域登记一个提示词变量。
        作用域值遮蔽全局；非法或重复名会抛。
        提供方可返回 None（对齐 undefined），但渲染引用该值的段落随后失败。
        返回精确 Cordis effect 拆除器"""
        if not 是否合法变量名(变量名):
            raise 系统提示词错误('非法的提示词变量名 "'+变量名+'"（必须匹配 '+变量名规则文本+'）')
        def 插入(当前层):
            '插入本变量提供方到该层具名表'
            return 当前层.变量.插入(变量名,提供方)
        return 自身.层集.副作用(自身.ctx,插入,{'标签':'systemPrompt.variable()'})

    def 刷新上下文(自身,组装,上下文=None):
        """为请求准入刷新已接受的已登记运行时事实。
        只由组装瀑布加入的上下文保留已接受值。当前抑制去掉可选上下文，缺失的必需登记按注册表顺序补回。
        段落、工具与插值变量保留已接受组装"""
        if 上下文 is None:
            上下文={}
        作用域=上下文['scope'] if 'scope' in 上下文 else None
        def 获取层上下文(提示词层对象):
            '取出该层上下文表，供作用域合并'
            return 提示词层对象.上下文表
        # 按作用域合并登记，并记下还没出现过的必需项
        提供方表=自身.层集.合并(作用域,获取层上下文)
        已抑制=任意层抑制(自身.层集,作用域)
        必需={}
        for 条目名,条目 in 提供方表.items():
            if 条目.get('required') is True:
                必需[条目名]=条目

        # 已接受列表里：抑制时丢掉可选项；没有登记的保留瀑布值
        上下文列表=[]
        for 先前上下文 in 组装['contexts']:
            提供方=提供方表.get(先前上下文['name'])
            必需.pop(先前上下文['name'],None)
            if 已抑制 and (提供方 is None or 提供方.get('required') is not True):
                continue
            if 提供方 is None:
                上下文列表.append(先前上下文)
            else:
                上下文列表.append(解析上下文(提供方,上下文))

        # 缺席的必需项按 order 插回，不附在末尾
        for 提供方 in list(必需.values()):
            插入下标=len(上下文列表)
            下标=0
            for 条目 in 上下文列表:
                下一=提供方表.get(条目['name'])
                if 下一 is not None and 下一['order']>提供方['order']:
                    插入下标=下标
                    break
                下标+=1
            上下文列表.insert(插入下标,解析上下文(提供方,上下文))
        结果=dict(组装)
        结果['contexts']=上下文列表
        return 结果

    def 组装(自身,上下文=None):
        """组装全局与作用域提供方，脱离工具参数，应用规范排序，再执行组装瀑布。
        作用域段落与变量遮蔽全局。
        返回的瀑布值是权威的，除了有效完整段落之后被还原成唯一提示词段落；活动抑制器只保留必需上下文"""
        if 上下文 is None:
            上下文={}
        作用域=上下文['scope'] if 'scope' in 上下文 else None
        作用域层列表=自身.层集.链上层(作用域)
        运行时上下文已抑制=任意层抑制(自身.层集,作用域)

        # 变量先取全局。链从远到近，所以最近的作用域覆盖同名
        变量表={}
        for 变量名,提供方 in 自身.层集.全局.变量.items():
            变量表[变量名]=提供方(上下文)
        for 当前层 in 作用域层列表:
            for 变量名,提供方 in 当前层.变量.items():
                变量表[变量名]=提供方(上下文)
        def 获取层段落(提示词层对象):
            '取出该层段落表，供作用域合并'
            return 提示词层对象.段落
        def 获取层上下文(提示词层对象):
            '取出该层上下文表，供作用域合并'
            return 提示词层对象.上下文表
        段落按名=自身.层集.合并(作用域,获取层段落)
        上下文按名=自身.层集.合并(作用域,获取层上下文)

        # 快照工具提供方。参数在这里克隆，避免和注册表共用一份
        提供方列表=list(自身.层集.全局.工具提供方)
        for 当前层 in 作用域层列表:
            提供方列表.extend(当前层.工具提供方)
        收集=[]
        登记过的工具名=set()
        for 提供方 in 提供方列表:
            结果=提供方(上下文)
            模式列表=[]
            for 工具 in 结果['schemas']:
                模式={'name':工具['name'],'description':工具['description'],'parameters':克隆(工具['parameters'])}
                if 工具.get('deferLoading') is True:
                    模式['deferLoading']=True
                模式列表.append(模式)
            限制前的名称=结果['knownNames'] if 'knownNames' in 结果 else None
            if 限制前的名称 is None:
                限制前的名称=[]
                for 工具 in 模式列表:
                    限制前的名称.append(工具['name'])
            收集.extend(模式列表)
            for 已知工具名 in 限制前的名称:
                登记过的工具名.add(已知工具名)

        # 多于一个 complete 段落就失败。文本在进瀑布前求值
        段落定义=list(段落按名.values())
        段落定义.sort(key=段落排序键)
        完整定义=[]
        for 段落条目 in 段落定义:
            if 'complete' in 段落条目 and 段落条目['complete'] is True:
                完整定义.append(段落条目)
        if len(完整定义)>1:
            raise 系统提示词错误('有多个完整提示词段落同时生效：'+', '.join(紧凑json编码(段落条目['name']) for 段落条目 in 完整定义))
        完整段落=None
        段落列表=[]
        for 段落条目 in 段落定义:
            文本值=段落条目['text']
            if callable(文本值):
                文本值=文本值(上下文)
            带插值='interpolate' in 段落条目
            解析后条目=解析条目(
                段落条目['name'],文本值,
                段落条目['interpolate'] if 带插值 else None,带插值,
            ).组字典()
            if 'complete' in 段落条目 and 段落条目['complete'] is True:
                完整段落=dict(解析后条目)
            段落列表.append(解析后条目)
        上下文定义=list(上下文按名.values())
        上下文定义.sort(key=条目顺序)
        上下文列表=[]
        for 条目 in 上下文定义:
            if 运行时上下文已抑制 and 条目.get('required') is not True:
                continue
            上下文列表.append(解析上下文(条目,上下文))
        组装结果={
            'sections':段落列表,
            'contexts':上下文列表,
            'tools':排序工具(收集,自身.工具顺序,登记过的工具名),
            'variables':变量表,
        }
        def 内建(*位置参数):
            '瀑布内建：交回本轮从登记表建出的组装'
            return 组装结果
        瀑布结果=自身.ctx.链式拦截(作用域目标(自身,作用域),'system-prompt/assemble',组装结果,上下文,内建)

        # 瀑布之后把完整段落还原成唯一一段，并丢掉可选上下文
        if 完整段落 is None and not 运行时上下文已抑制:
            return 瀑布结果
        结果=dict(瀑布结果)
        if 完整段落 is not None:
            结果['sections']=[完整段落]
        if 运行时上下文已抑制:
            必需名=set()
            for 条目 in 上下文按名.values():
                if 条目.get('required') is True:
                    必需名.add(条目['name'])
            结果['contexts']=[上下文档 for 上下文档 in 瀑布结果['contexts'] if 上下文档['name'] in 必需名]
        return 结果

# system-prompt/assemble 是瀑布：作用域监听器只收到该作用域的组装，返回值权威。完整段落在瀑布之后还原
# system-prompt/change 在任一提供方变更时发出，不过滤

__all__=(
    '人设前缀段落名','人设后缀段落名','人设段落名','人设顺序','工具顺序其余',
    '渲染提示词','拼接上下文章节','渲染上下文章节',
    '系统提示词',
)#仅中文公开名；Cordis 槽 Config/default 另见类与模块尾

系统提示词.Config=系统提示词.配置#Cordis Config 槽
default=系统提示词#Cordis 默认导出槽
