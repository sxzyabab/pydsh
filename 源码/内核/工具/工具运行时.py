'''工具服务：作用域注册表、四站执行管线与唯一的执行器选择。

四站的顺序只写一次：`执行(输入)` 就是 `准备 >> 派发 >> 最终化 >> 收尾`
这条管线。`派发车道` 按同一顺序在有序线程里调用四个公开站方法，
因此写进会话的事件次序恒等于调用方交件的次序。
'''
import threading
from ...基础设施.通用工具 import 获取内部数据
from ...工具.值 import 快照json值
from ...依赖.cordis import 服务
from ..作用域 import 作用域层集,作用域目标,获取作用域,获取作用域链
from .异常 import 工具错误,工具未找到错误,工具输出错误,执行器不可用错误
from .执行 import 并发模式,工具执行,工具结果,待派发,已落定
from .结果归整 import (
    错误消息,
    从内容取失败消息,
    物化呈现,
    投影失败,
    快照投影,
    快照工具值,
    工具错误结果,
)
from .工具定义 import 工具定义,定义工具
from .json模式 import 校验json模式值
from .作用域层 import 工具层
from .执行管线 import 调用状态,准备站,派发站,最终化站,收尾站
from .工具常量 import (
    默认最大并行调用,仅代码指令,sdk渲染器,呈现方式,解析并行上限,
    默认允许,默认接受,守卫层,执行器层,审批请求,
)
from .运行代码 import 运行代码名

__all__=(
    '工具运行时','解析并行上限','仅代码指令','sdk渲染器','默认最大并行调用',
)


class 工具运行时(服务):
    'ctx 键是 tools，空配置因上限在执行器'
    依赖=['systemPrompt']
    配置={}

    def __init__(自身,ctx,配置=None):
        '建三层登记表，并把工具投影接到系统提示词'
        super().__init__(ctx,'tools')
        自身.ctx=ctx
        自身._规范结果={}#结果 → 所属派发令牌，强引用保存，禁用弱引用
        自身._层集=作用域层集(工具层,自身._通知变更)#工具、限制与呈现方式
        自身._守卫层集=作用域层集(守卫层,自身._通知变更)#在线守卫
        自身._执行器层集=作用域层集(执行器层,自身._通知变更)#每个作用域的
        自身._单次调用=(
            准备站(自身) >> 派发站(自身) >> 最终化站(自身) >> 收尾站(自身)
        )#单次调用的唯一顺序
        ctx.systemPrompt.工具(自身._提供模式)#顺序校验与模型模式都从这来

    def _通知变更(自身):
        '登记、限制、呈现或执行器变化时通知观察者'
        自身.ctx.广播('tools/change')

    def 登记(自身,定义):
        '全局或在调用智能体作用域登记一个工具，返回精确拆除器'
        定义=自身._归一工具(定义)
        def 插入(当前层):
            '插入具名表'
            return 当前层.工具.插入(定义.名称,定义)
        return 自身._层集.副作用(自身.所属上下文,插入,{'标签':'tools.register()'})

    def _归一工具(自身,定义):
        '作者直接给字典时按 定义工具 编译'
        if isinstance(定义,dict):
            定义=定义工具(定义)
        if not isinstance(定义,工具定义):
            raise 工具错误('tools.登记() 只接受 定义工具() 的结果或作者字典')
        return 定义

    def 限制(自身,过滤器):
        '为调用智能体作用域限制继承工具。allow 与 deny 至少给一个'
        # 全局作用域与空过滤器直接拒绝
        作用域=获取作用域(自身.所属上下文)
        if 作用域 is None:
            raise 工具错误(
                'tools.限制() 必须在有作用域的上下文（agent.ctx）里调用：'
                +'全局限制会遮住每个智能体，请改为对目标智能体拒绝'
            )
        if not isinstance(过滤器,dict):
            raise 工具错误('tools.限制() 需要 dict')
        白名单=过滤器.get('allow')
        黑名单=过滤器.get('deny')
        if 白名单 is None and 黑名单 is None:
            raise 工具错误('tools.限制({}) 是空操作：请给出 allow 和/或 deny')
        # 编译 allow/deny，并拒绝点名 run_code
        编译={}
        if 白名单 is not None:
            可限制=自身._可限制名(作用域)
            未知名=[名 for 名 in 白名单 if 名 not in 可限制]
            if len(未知名)>0:
                已知=', '.join(sorted(可限制)) or '(none)'
                raise 工具错误(
                    'tools.限制() 点名了未知的继承工具 '
                    +', '.join('"'+名+'"' for 名 in 未知名)+'；已知继承工具：'+已知
                )
            编译['allow']=frozenset(白名单)
        if 黑名单 is not None:
            编译['deny']=frozenset(黑名单)
        全部=[*(白名单 or []),*(黑名单 or [])]
        if 运行代码名 in 全部:
            raise 工具错误(
                'tools.限制() 不能点名保留的 PTC 程序入口 "'+运行代码名
                +'"；请限制程序内部能调用的工具'
            )
        def 追加(当前层):
            '追加一条独立可拆除的限制'
            return 当前层.限制.追加(编译)
        return 自身._层集.副作用(自身.所属上下文,追加,{'标签':'tools.restrict()'})

    def 守卫(自身,守卫函数):
        '在 tools/pre-execute 之后登记一条单调守卫'
        def 追加(当前层):
            '追加一条独立可拆除的守卫'
            return 当前层.守卫.追加(守卫函数)
        return 自身._守卫层集.副作用(
            自身.所属上下文,追加,{'标签':'tools.guard()','通知':False}
        )

    def 呈现为(自身,模式值):
        '用给定方式呈现调用作用域的工具：native 直接列出，ptc 只列传输'
        if 模式值 not in 呈现方式:
            raise 工具错误('tools.呈现为() 只接受 "native" 或 "ptc"')
        def 设置(当前层):
            '每层只许声明一次'
            if 当前层.模式 is not None:
                raise 工具错误('本作用域已经声明过工具呈现；先拆除旧的声明')
            当前层.模式=模式值
            def 撤销():
                '撤回声明'
                当前层.模式=None
            return 撤销
        return 自身._层集.副作用(
            自身.所属上下文,设置,{'标签':'tools.presentAs()','通知':False}
        )

    def 获取(自身,工具名文本,作用域=None):
        '按一个作用域看见的样子查找工具'
        链=自身._层集.链上层(作用域)
        自身层=自身._层集.窥视(作用域)
        if 自身层 is not None and 工具名文本 in 自身层.工具:
            return 自身层.工具[工具名文本]
        if not all(层.接纳(工具名文本) for 层 in 链):
            return None
        for 层 in reversed(链):
            if 层 is 自身层:
                continue
            if 工具名文本 in 层.工具:
                return 层.工具[工具名文本]
        if 工具名文本 in 自身._层集.全局.工具:
            return 自身._层集.全局.工具[工具名文本]
        return None

    def 可见定义(自身,作用域=None):
        '可见的已登记工具，不含 run_code 传输'
        链=自身._层集.链上层(作用域)
        自身层=自身._层集.窥视(作用域)
        def 接纳(名):
            '链上每条限制都接纳'
            return all(层.接纳(名) for 层 in 链)
        可见={}
        for 名,定义 in 自身._层集.全局.工具.items():
            if 接纳(名):
                可见[名]=定义
        for 层 in 链:
            if 层 is 自身层:
                continue
            for 名,定义 in 层.工具.items():
                if 接纳(名):
                    可见[名]=定义
        if 自身层 is not None:
            for 名,定义 in 自身层.工具.items():
                可见[名]=定义
        return [定义 for 名,定义 in 可见.items() if 名!=运行代码名]

    def 投影模式(自身,定义,脱离参数=False):
        '把一个定义投影到白名单的面向模型模式字段'
        参数=定义.参数模式
        if 脱离参数:
            try:
                参数=快照json值(参数)
            except ValueError as 错误:
                raise 工具错误(
                    '工具 "'+定义.名称+'" 的参数在投影前必须是无损 JSON：'+str(错误)
                ) from None
        模式={'name':定义.名称,'description':定义.说明,'parameters':参数}
        if 定义.延后装载:
            模式['deferLoading']=True
        return 模式

    def 诸模式(自身,作用域=None):
        '把可见定义投影成面向模型的模式列表'
        return [自身.投影模式(定义,True) for 定义 in 自身.可见定义(作用域)]

    def 执行模式(自身,执行输入):
        '按调用方可见的定义给一次调用分类。缺失或分类失败一律独占'
        定义=自身.获取(执行输入.get('name'),执行输入.get('agent'))
        if 定义 is None:
            return 并发模式.独占
        if 定义.判断可并行(执行输入.get('arguments')):
            return 并发模式.并行
        return 并发模式.独占

    def 整形派发日志(自身,派发):
        '对一次已落定子派发跑 tools/ptc-dispatch-log 瀑布'
        def 默认(*_位置参数):
            '不改副本。瀑布会带载荷与最内层续体调进来'
            return 派发['content']
        return 自身._拦截(
            'tools/ptc-dispatch-log',派发['exec'].智能体,派发,默认
        )

    def 设置执行器(自身,执行器):
        '在调用作用域挂上执行器，登记它拥有的提示词段与 PTC 传输'
        # 提示词段、执行器与传输一起登记，失败则按反序拆掉
        调用方=自身.所属上下文
        拆除列表=[]
        try:
            for 段落 in getattr(执行器,'段落表',()):
                拆除列表.append(调用方.systemPrompt.段落(段落.组字典()))
            def 设置(当前层):
                '每层只许一个执行器'
                if 当前层.执行器 is not None:
                    raise 工具错误('本作用域已经设置过工具执行器；先拆除旧的再设置新的')
                当前层.执行器=执行器
                def 撤销():
                    '撤回执行器'
                    当前层.执行器=None
                return 撤销
            拆除列表.append(自身._执行器层集.副作用(
                调用方,设置,{'标签':'tools.setExecutor()'}
            ))
            if hasattr(执行器,'要求传输'):
                拆除列表.append(自身.登记(执行器.要求传输()))
        except Exception:
            for 拆 in reversed(拆除列表):
                拆()
            raise
        def 拆除():
            '先撤传输与执行器，再撤提示词段'
            for 拆 in reversed(拆除列表):
                拆()
        return 拆除

    def 读取执行器(自身,作用域=None):
        '没有登记时返回 None；不抛'
        for 层 in 自身._执行器层链(作用域):
            if 层.执行器 is not None:
                return 层.执行器
        return None

    def 选择执行器(自身,作用域=None):
        '解析最近的执行器；缺失则抛出，不许落到另一个执行器'
        执行器=自身.读取执行器(作用域)
        if 执行器 is None:
            raise 执行器不可用错误()
        return 执行器

    def _执行器层链(自身,作用域=None):
        '最近作用域在前，全局在最后'
        层列表=[]
        if 作用域 is not None:
            for 键 in 获取作用域链(作用域):
                层=自身._执行器层集.窥视(键)
                if 层 is not None:
                    层列表.append(层)
        层列表.append(自身._执行器层集.全局)
        return 层列表

    def _提供模式(自身,上下文=None):
        '系统提示词的工具提供方：按呈现方式投影可见定义与已知名'
        作用域=None
        if isinstance(上下文,dict):
            作用域=上下文.get('scope')
        呈现=自身.解析呈现(作用域)
        if 呈现=='native':
            模式列表=[自身.投影模式(定义,True) for 定义 in 自身.可见定义(作用域)]
            已知=[模式['name'] for 模式 in 模式列表]+自身._已知名(作用域)
            return {'schemas':模式列表,'knownNames':list(dict.fromkeys(已知))}
        执行器=自身.选择执行器(作用域)
        if not hasattr(执行器,'拒绝直接调用'):
            raise 工具错误(
                'tools: 声明了 ptc 呈现，但当前执行器不是 PTC 执行器；'
                +'请挂上 工具注册表_ptc'
            )
        描述=执行器.描述(自身.可见定义(作用域))
        已知=list(描述.get('knownNames') or [])
        if len(已知)==0:
            已知=[模式['name'] for 模式 in 描述['schemas']]
        已知=已知+自身._已知名(作用域)
        return {'schemas':描述['schemas'],'knownNames':list(dict.fromkeys(已知))}

    def 解析呈现(自身,作用域=None):
        '最近作用域声明的呈现方式，否则按执行器种类定，再否则 native'
        if 作用域 is not None:
            for 层 in reversed(自身._层集.链上层(作用域)):
                if 层.模式 is not None:
                    return 层.模式
        if 自身._层集.全局.模式 is not None:
            return 自身._层集.全局.模式
        执行器=自身.读取执行器(作用域)
        if 执行器 is not None and hasattr(执行器,'要求传输'):
            return 'ptc'
        return 'native'

    def _已知名(自身,作用域=None):
        '一个作用域贡献能提供的全部工具名，限制之前'
        名字=set(自身._层集.全局.工具.keys())
        for 层 in 自身._层集.链上层(作用域):
            名字.update(层.工具.keys())
        return sorted(名字)

    def _可限制名(自身,作用域):
        '一个作用域能限制的继承工具名'
        名字=set(自身._层集.全局.工具.keys())
        自身层=自身._层集.窥视(作用域)
        for 层 in 自身._层集.链上层(作用域):
            if 层 is 自身层:
                continue
            名字.update(层.工具.keys())
        return 名字

    def 准备(自身,执行输入):
        '铸造执行、快照参数、拒绝直呼，再跑预执行策略、审批与守卫'
        # 先快照参数并拒绝直呼，失败就落成错误结果
        执行=自身._铸造执行(执行输入)
        try:
            执行.参数=快照json值(执行.参数)
            定义=自身.获取(执行.工具名,执行.智能体)
            执行.定义=定义
            if 定义 is not None:
                执行.模式=自身.投影模式(定义,False)
            执行器=自身.读取执行器(执行.智能体)
            if (执行.父令牌 is None
                    and 执行器 is not None and hasattr(执行器,'拒绝直接调用')):
                拒绝=执行器.拒绝直接调用(执行.工具名)
                if 拒绝 is not None:
                    return 已落定(执行,工具错误结果(拒绝),False)
        except ValueError:
            return 已落定(
                执行,工具错误结果(工具错误('工具执行参数必须是无损 JSON')),False
            )
        except Exception as 错误:
            return 已落定(执行,工具错误结果(错误),False)
        # 预执行、审批与守卫都通过后才进入待派发
        try:
            决定=自身._拦截('tools/pre-execute',执行.智能体,执行,默认允许)
            if not isinstance(决定,dict):
                raise 工具错误('tools/pre-execute 决策必须是 dict')
            if 决定.get('kind')=='ask':
                决定=自身._审批决定(执行,决定)
            if 决定.get('kind')=='cancel':
                return 已落定(执行,自身._取消前结果(),True)
            if 决定.get('kind')=='deny':
                return 已落定(执行,自身._拒绝结果(
                    决定.get('reason') or '工具调用被拒绝',决定.get('info')
                ),True)
            if 决定.get('kind')!='allow':
                raise 工具错误(
                    'tools/pre-execute 决策非法：'+repr(决定.get('kind'))
                )
            原因=自身.求守卫原因(执行)
            if 原因 is not None:
                理由,信息=自身._拆分守卫原因(原因)
                return 已落定(执行,自身._拒绝结果(理由,信息),True)
        except Exception as 错误:
            return 已落定(执行,工具错误结果(错误),False)
        return 待派发(执行)

    def 派发(自身,执行):
        '跑环绕派发与工具函数体，再把结局归一成注册表认可的形态'
        def 派发函数体(*_位置参数):
            '瀑布内建派发：瀑布会带载荷与最内层续体调进来，载荷不在这里读'
            return 自身._派发函数体(执行)
        try:
            结果=自身._拦截('tools/execute',执行.智能体,执行,派发函数体)
            if not isinstance(结果,工具结果):
                结果=工具结果.自字典(结果)
            结果=自身._归一派发结果(执行,结果)
            if len(执行.推迟的上下文)>0:
                结果=结果.换成(
                    附加上下文=执行.推迟的上下文+结果.附加上下文
                )
                执行.推迟的上下文=[]
        except Exception as 错误:
            return 已落定(执行,工具错误结果(错误),False)
        return 已落定(执行,结果,True)

    def 最终化(自身,执行,结果):
        '内容投影与 tools/post-execute；策略失败转成错误结果'
        try:
            物化=物化呈现(结果)
            投影=执行.取走内容投影()
            if 投影 is not None:
                内容=投影(执行,物化)
                if 内容 is not None:
                    物化=dict(物化)
                    物化['content']=快照投影(执行.工具名,'projectContent',内容)
            决策=自身._拦截(
                'tools/post-execute',执行.智能体,执行,物化,默认接受
            )
            return 自身._应用后执行决策(执行,结果,决策)
        except Exception as 错误:
            return 工具错误结果(错误)

    def 收尾(自身,执行,结果):
        '物化、应用内容最终化，再通知权威结果并交回线值'
        try:
            物化=物化呈现(结果)
        except Exception as 错误:
            物化=物化呈现(工具错误结果(错误))
        最终化器=执行.取走内容最终化()
        if 最终化器 is not None:
            try:
                内容=最终化器(执行,物化)
                if 内容 is not None:
                    物化=dict(物化)
                    物化['content']=快照投影(
                        执行.工具名,'finalizeContent',内容
                    )
            except Exception as 错误:
                物化=物化呈现(工具错误结果(错误))
        自身._发出(执行.智能体,'tools/result',执行,物化)
        return 物化

    def 执行(自身,执行输入):
        '同步跑完一次调用的四站，交回线值'
        return 自身._单次调用.接收(调用状态(执行输入))

    def _铸造执行(自身,执行输入):
        '铸造一次工具调用的执行对象'
        调用号=执行输入['callId']
        return 工具执行(
            令牌=object(),
            调用号=调用号,
            根调用号=执行输入.get('rootCallId') or 调用号,
            工具名=执行输入['name'],
            智能体=执行输入.get('agent'),
            父令牌=执行输入.get('parent'),
            参数=执行输入.get('arguments'),
        )

    def _派发函数体(自身,执行):
        '用捕获的定义跑函数体，产出规范成功结果；函数体与输出违规都转成错误结果'
        定义=执行.定义
        try:
            if 定义 is None:
                raise 工具未找到错误(执行.工具名)
            当前=自身.获取(执行.工具名,执行.智能体)
            if 当前 is not 定义:
                raise 工具未找到错误(执行.工具名)
            值=定义(执行)
            return 自身._创建成功结果(执行,定义,值)
        except Exception as 错误:
            return 工具错误结果(错误)

    def _创建成功结果(自身,执行,定义,候选):
        '快照、校验、渲染，并可选投影一次成功函数体值'
        快照=快照工具值(定义.名称,候选)
        违规=校验json模式值(定义.输出模式,快照,'value')
        if len(违规)>0:
            raise 工具输出错误(定义.名称,违规)
        try:
            渲染=定义.渲染结果(执行,快照)
        except Exception as 错误:
            raise 投影失败(定义.名称,'render',错误)
        内容=快照投影(定义.名称,'render',渲染)
        元数据=None
        if 定义.呈现元数据 is not None:
            try:
                元数据=定义.渲染元数据(执行,快照)
            except Exception as 错误:
                raise 投影失败(定义.名称,'presentationMeta',错误)
            元数据=快照投影(定义.名称,'presentationMeta',元数据)
        结果=工具结果(
            内容=内容,
            是否错误=False,
            元数据=元数据,
            结束本轮=执行.要结束本轮,
            函数体值=快照,
        )
        return 自身._标记规范(执行,结果)

    def _归一派发结果(自身,执行,结果):
        '环绕包装器写出的结果按所属输出约定归一'
        if 自身._规范结果.get(结果) is 执行.令牌:
            return 结果
        if 结果.是否错误:
            return 自身._标记规范(执行,结果)
        定义=执行.定义
        if 定义 is None:
            raise 工具未找到错误(执行.工具名)
        新=自身._创建成功结果(执行,定义,结果.函数体值)
        if len(结果.附加上下文)>0:
            新=新.换成(附加上下文=结果.附加上下文)
        return 新

    def _标记规范(自身,执行,结果):
        '只把本次派发归一过的结果认作规范结果'
        自身._规范结果[结果]=执行.令牌
        return 结果

    def _应用后执行决策(自身,执行,结果,决策):
        '接受、替换或拦截一次已派发结果'
        # block 把反馈收成错误结果
        if not isinstance(决策,dict):
            raise 工具错误('tools/post-execute 决策必须是 dict')
        种类=决策.get('kind')
        if 种类=='block':
            反馈=list(决策['feedback'])
            消息=从内容取失败消息(反馈)
            失败={'message':消息}
            if 决策.get('info') is not None:
                失败['info']=决策['info']
            新=工具结果(
                内容=反馈,
                是否错误=True,
                错误=失败,
                附加上下文=list(决策.get('additionalContexts') or []),
            )
            return 自身._标记规范(执行,新)
        if 种类!='accept':
            raise 工具错误('tools/post-execute 决策非法：'+repr(种类))
        if 'content' in 决策 and 'value' in 决策:
            raise TypeError('tools/post-execute 接受决策不能同时替换 value 与 content')
        # accept 时可以替换 value 或 content，不能两样一起换
        附加上下文=list(结果.附加上下文)
        附加上下文.extend(决策.get('additionalContexts') or [])
        if 'value' in 决策:
            if 结果.是否错误:
                raise TypeError('tools/post-execute 不能替换失败结果的 value')
            定义=执行.定义
            if 定义 is None:
                raise 工具未找到错误(执行.工具名)
            新=自身._创建成功结果(执行,定义,决策['value'])
            if len(附加上下文)>0:
                新=新.换成(附加上下文=附加上下文)
            return 新
        内容=结果.内容
        if 'content' in 决策:
            内容=快照投影(执行.工具名,'post-execute',决策['content'])
        新=结果.换成(内容=内容,附加上下文=附加上下文)
        return 自身._标记规范(执行,新)

    def 求守卫原因(自身,执行):
        '全局然后作用域链守卫层的第一条单调拒绝'
        for 层 in [自身._守卫层集.全局,*自身._守卫层集.链上层(执行.智能体)]:
            for 守卫 in 层.守卫:
                原因=守卫(执行)
                if 原因 is not None:
                    return 原因
        return None

    def _拆分守卫原因(自身,原因):
        '守卫可以给字符串，也可以给带 info 的结构'
        if isinstance(原因,dict):
            return 原因.get('reason') or '工具调用被守卫拒绝',原因.get('info')
        return str(原因),None

    def _审批决定(自身,执行,询问):
        '把一次 ask 决策经审批服务解析成允许或拒绝'
        # 没有审批通道或没有智能体时直接拒绝
        审批=自身.所属上下文.获取服务('approval')
        理由=询问.get('reason')
        if 审批 is None:
            return {
                'kind':'deny',
                'reason':理由 or '工具 "'+执行.工具名+'" 需要审批，但没有可用的审批通道',
            }
        if 执行.智能体 is None:
            return {
                'kind':'deny',
                'reason':'工具 "'+执行.工具名+'" 需要审批，但这次调用没有可路由的智能体',
            }
        请求=审批请求(
            执行.智能体,执行.工具名,执行.调用号,
            理由,询问.get('displayReason'),
        )
        # allowed-once 才放行，其余结果都收成拒绝
        结果=审批.请求(请求.组字典())
        if 结果=='allowed-once':
            return {'kind':'allow'}
        if 结果=='rejected':
            return {'kind':'deny','reason':'用户拒绝了工具 "'+执行.工具名+'"'}
        if 结果=='cancelled':
            return {'kind':'deny','reason':'工具 "'+执行.工具名+'" 的批准已取消'}
        return {
            'kind':'deny',
            'reason':'工具 "'+执行.工具名+'" 需要审批，但审批通道不可用',
        }

    def _拒绝结果(自身,理由,信息=None):
        '策略拒绝与守卫拒绝的规范错误结果'
        失败={'message':理由}
        if 信息 is not None:
            失败['info']=信息
        return 工具结果(
            内容=[{'type':'text','text':'错误: '+理由}],
            是否错误=True,
            错误=失败,
        )

    def _取消前结果(自身):
        '派发前被取消的规范结果'
        return 工具结果(
            内容=[{'type':'text','text':'错误: 派发前工具调用已中止'}],
            是否错误=True,
            错误={
                'message':'派发前工具调用已中止',
                'info':{'name':'AbortError','code':'TOOL_ABORTED_BEFORE_DISPATCH'},
            },
        )

    def _拦截(自身,名称,作用域,载荷,*剩余):
        '经作用域载体执行一次瀑布'
        return 自身.所属上下文.链式拦截(
            作用域目标(自身,作用域),名称,载荷,*剩余
        )

    def _发出(自身,作用域,名称,*载荷):
        '在作用域内发即忘通知；监听失败只记日志'
        执行上下文=自身.所属上下文
        载体=作用域目标(自身,作用域)
        参数=[载体,名称,*载荷]
        事件总线=获取内部数据(执行上下文,'属性链')['事件']
        for 回调 in 获取内部数据(事件总线,'解析监听器')(事件总线,'emit',参数):
            try:
                回调(*参数)
            except Exception as 错误:
                执行上下文.日志.警告(
                    '工具事件 "'+名称+'" 监听器抛错: '+错误消息(错误)
                )

    #英文别名：旧调用点仍在用，统一转中文实现
    register=登记
    get=获取
    guard=守卫
    restrict=限制
    schemas=诸模式
    setExecutor=设置执行器

工具运行时.Config=工具运行时.配置#Cordis Config 槽
default=工具运行时#Cordis 默认导出槽
