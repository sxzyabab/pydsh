'桥本体：把 Claude Code 模组的钩子接到宿主扩展点'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import json,threading
from dataclasses import dataclass as 数据类
from ...基础设施.通用工具 import 当前毫秒
from ...工具.线程调度 import 线程调度器
from ...内核.会话 import 会话标识
from ...内核.作用域 import 上下文作用域标签
from ...内核.工具 import 模式校验工具
from ...依赖.cordis import 服务
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话,会话事件
    from ...内核.工具 import 工具执行
from .值 import 记录,编码json
from .链 import 改写被拒错误
from .引擎 import 模组引擎
from .宿主操作 import 创建宿主操作,工具调用结果来自,模组接口版本
from .表面 import 表面表
from .工具名 import 创建工具名别名,默认工具别名
from .匹配器 import 已知事件
from .定义模组 import 定义模组,模组配置模式
from .提示改写 import (
    断言正数,块文本,人的消息,改写提示文本,附上上下文,收下提示提交,折助手,
    json值,读取键,严格同,模组代答,
)

__all__=[
    '桥配置','配置模式','分离运行','克劳德代码模组','claude代码_模组插件','宿主引发事件',
]

宿主引发事件=frozenset([
    'session.start','session.end','prompt.submit','turn.start','turn.complete','tool.call','command.run','ui.render',
])#这个宿主会引发的事件。别的已知事件可以登记，但会报成未服务
改写说明='.agents/notes/proposed/feature/2026-06-30-pre-tool-input-rewrite.md'#参数改写还没接上，错误里指向这份说明

def 现在毫秒()->int:
    '墙钟毫秒，用来记回合开始与耗时'
    return 当前毫秒()

@数据类(frozen=True)
class 模组部署配置:
    '校验后的 Claude Code 模组部署设置'
    钩子超时毫秒:object
    捕获超时毫秒:object
    进程超时毫秒:object
    条带列:object
    条带行:object
    工具别名:object

class 桥配置:
    '钩子时限、工具别名，以及条带报给 ui.render 的列数行数'
    def 校验数据(自身,数据:object=None)->模组部署配置:
        '缺省补上数字。toolAliases 没有就省略。非法值在挂载时失败'
        if 数据 is None:
            数据={}
        if not isinstance(数据,dict):
            raise ValueError('claude-code-mods：配置必须是对象')
        结果={
            'hookTimeoutMs':10000,
            'catchTimeoutMs':1000,
            'processTimeoutMs':30000,
            'bandColumns':120,
            'bandRows':10,
        }
        for 字段名 in 结果:
            if 字段名 not in 数据 or 数据[字段名] is None:
                continue
            配置数字=数据[字段名]
            if isinstance(配置数字,bool) or not isinstance(配置数字,(int,float)):
                raise ValueError('claude-code-mods：'+字段名+'必须是数字')
            结果[字段名]=配置数字#收下，正数留给构造器
        别名=None
        if 'toolAliases' in 数据 and 数据['toolAliases'] is not None:
            别名=数据['toolAliases']
            if not isinstance(别名,dict):
                raise ValueError('claude-code-mods：toolAliases 必须是对象')
            for 模组侧名,宿主名 in 别名.items():
                if not isinstance(模组侧名,str) or not isinstance(宿主名,str):
                    raise ValueError('claude-code-mods：toolAliases 的键和值都必须是字符串')
            别名=dict(别名)
        return 模组部署配置(
            结果['hookTimeoutMs'],结果['catchTimeoutMs'],结果['processTimeoutMs'],
            结果['bandColumns'],结果['bandRows'],别名,
        )

配置模式=桥配置()#框架 Config 槽

class 分离运行:
    '桥卸掉时要等的那些后台运行。失败记一行，不变成没人接的异常'
    def __init__(自身,报告:可调用):
        '报告收失败的一行'
        自身.报告=报告
        自身.待定=set()
        自身.锁=threading.Lock()

    def 跟踪(自身,标签:str,动作:可调用):
        '在守护线程里跑。失败只记一行'
        def 体():
            '跑完把自己从待定表拿掉'
            try:
                动作()
            except Exception as 错误:
                自身.报告(标签+'失败：'+str(错误))
            finally:
                with 自身.锁:
                    自身.待定.discard(线程)
        线程=threading.Thread(target=体,daemon=True)#不挡住进程退出
        with 自身.锁:
            自身.待定.add(线程)#排空能等得到
        线程.start()

    def 排空(自身):
        '等到此刻已经跟踪的运行结束'
        with 自身.锁:
            待等=list(自身.待定)
        for 线程 in 待等:
            线程.join()

class 克劳德代码模组(服务):
    '已加载的模组、它们的钩子，以及从宿主扩展点把事件引发出去的监听器'
    def __init__(自身,上下文:上下文,配置值:object=None):
        '登记 claudeCodeMods，并接上会话、回合、提示和工具'
        super().__init__(上下文,'claudeCodeMods')
        #直接构造没走配置槽时，仍用同一套缺省
        if type(配置值) is not 模组部署配置:
            配置值=配置模式.校验数据(配置值)
        钩子超时=配置值.钩子超时毫秒
        捕获超时=配置值.捕获超时毫秒
        进程超时=配置值.进程超时毫秒
        条带列=配置值.条带列
        条带行=配置值.条带行
        断言正数('hookTimeoutMs',钩子超时)
        断言正数('catchTimeoutMs',捕获超时)
        断言正数('processTimeoutMs',进程超时)
        断言正数('bandColumns',条带列)
        断言正数('bandRows',条带行)
        别名=创建工具名别名(配置值.工具别名)
        调用来源={}
        模组命令=set()
        模组工具=set()
        自身.登记表={}#会话号到拆除器。空键是没有会话的那些
        def 报告(行:str):
            '记一条警告，前面加上桥的名字'
            上下文.日志.警告('claude-code-mods：'+行)
        def 智能体来自(会话号:str)->object|None:
            '注册表里这个会话的智能体。还没装上或已经拆了则 None'
            智能体们=上下文.获取服务('agents',False)
            if 智能体们 is None:
                return None
            return 智能体们.获取(会话标识(会话号))
        #会话结束和回合完成在后台跑，卸掉桥时要等它们
        分离=分离运行(报告)
        引擎盒={'引擎':None}#绘制回调晚于引擎构造
        def 绘制(会话号:str,输入:dict)->object|None:
            '向 ui.render 要这一会话的树。智能体已经不在就画空'
            智能体=智能体来自(会话号)
            if 智能体 is None:
                return None
            return 引擎盒['引擎'].发起('ui.render',输入,lambda 事件:None,{
                'binding':{'agent':智能体},
            })
        def 跑动作(会话号:str,回调:可调用):
            '跑按钮的 onPress。失败记一行，不打断条带'
            try:
                回调()
            except Exception as 错误:
                报告('按钮 onPress 失败：'+str(错误))
        表面=表面表({
            'columns':条带列,
            'rows':条带行,
            'render':绘制,
            'runAction':跑动作,
            'report':报告,
        })
        自身.表面=表面
        def 重画(会话号:str):
            '模组常在这次 $ 返回后才写状态，故推迟重画'
            def 稍后():
                '智能体还在才重画'
                try:
                    if 智能体来自(会话号) is not None:
                        表面.刷新(会话号)
                except Exception as 错误:
                    报告('条带重画失败：'+str(错误))
            线程调度器.排期(1,稍后)#排期不接受 0，改为 1 毫秒
        模组提交={}
        操作表=创建宿主操作({
            'ctx':上下文,
            'aliases':别名,
            'processTimeoutMs':进程超时,
            'registrations':自身.登记表,
            'callOrigins':调用来源,
            'modCommands':模组命令,
            'modTools':模组工具,
            'redraw':重画,
            'submitted':lambda 消息号,模组名:模组提交.__setitem__(消息号,模组名),
        })
        引擎=模组引擎({
            'ops':lambda 操作:操作表.get(操作),#没有的交给引擎自己的 state 和 clock
            'stateKey':lambda 绑定:'' if not isinstance(绑定,dict) or 绑定.get('agent') is None else 绑定['agent'].session.id,
            'budgetMs':钩子超时,
            'catchBudgetMs':捕获超时,
            'report':报告,
            'onStateRead':lambda 键,槽:表面.读取了状态(键,槽),
            'onStateWritten':lambda 键,槽:表面.写入了状态(键,槽),
        })
        引擎盒['引擎']=引擎
        自身.引擎=引擎
        def 卸掉模组():
            '拆条带、登记、引擎，最后等到后台运行结束'
            表面.丢弃()
            for 拥有 in list(自身.登记表.values()):
                for 拆除 in list(拥有):
                    拆除()
            自身.登记表.clear()
            引擎.丢弃()
            分离.排空()
        def 登记卸掉()->可调用:
            '副作用体立刻执行，返回的函数才是拆除器'
            return 卸掉模组
        上下文.副作用(登记卸掉,'claude-code-mods：卸掉模组')
        def 是根(智能体:object)->bool:
            '没有注册表时当成根。有注册表则必须在根列表里'
            智能体们=上下文.获取服务('agents',False)
            if 智能体们 is None:
                return True
            for 根 in 智能体们.诸根():
                if 根 is 智能体:
                    return True
            return False
        收到开始的根=set()
        def 智能体号(智能体:object)->dict:
            '子智能体才带 agentId。根不带'
            if 智能体 is not None and not 是根(智能体):
                return {'agentId':智能体.id}
            return {}
        回合表={}
        开过的回合={}
        替换表={}
        #只有根会话发出 session 事件
        def 智能体已创建(派发对象:object,载荷:dict):
            '根智能体创建后引发 session.start，再请条带画一次'
            智能体=载荷['agent']
            if not 是根(智能体):#子智能体不发会话事件
                return
            收到开始的根.add(智能体.session.id)#先记下，创建中途失败也会在拆除时收尾
            输入={
                'cwd':上下文.workingDirectory.确保目录(智能体),
                'surface':None,#这个宿主没有 Claude 的界面面
                'isInteractive':上下文.获取服务('userQuestions',False) is not None,#装了提问才算交互
            }
            引擎.发起('session.start',输入,lambda 事件:{'cwd':事件['cwd']},{
                'binding':{'agent':智能体},
            })
            重画(智能体.session.id)
        上下文.监听('agent/created',智能体已创建)
        def 智能体已拆除(派发对象:object,载荷:dict):
            '根若收过 session.start，就在后台引发 session.end。状态在钩子结束前仍可读'
            智能体=载荷['agent']
            会话号=智能体.session.id
            回合表.pop(会话号,None)
            开过的回合.pop(会话号,None)
            自身.登记表.pop(会话号,None)#命令和工具已随智能体上下文拆掉
            表面.忘掉(会话号)
            def 忘掉会话():
                '忘掉 $.state 并关掉这个会话的定时器'
                引擎.忘记会话(会话号)
            曾开始=会话号 in 收到开始的根
            收到开始的根.discard(会话号)
            if not 曾开始:
                分离.跟踪('会话清理',忘掉会话)
                return
            输入={'reason':'other','sessionId':会话号}
            def 结束():
                '引发 session.end。失败也要忘掉会话；忘掉成功则不再把引发的失败报出来'
                try:
                    引擎.发起('session.end',输入,lambda 事件:{'sessionId':事件['sessionId']},{
                        'binding':{'agent':智能体},
                    })
                except Exception:
                    忘掉会话()
                    return
                忘掉会话()
            分离.跟踪('session.end',结束)
        上下文.监听('agent/disposed',智能体已拆除)
        #进入模型前先跑提示提交和回合开始
        def 步骤前(派发对象:object,载荷:dict,下一步:可调用)->object:
            '人的提示先走 prompt.submit，回合的第一步再走 turn.start，然后才让循环继续'
            智能体=载荷['agent']
            消息们=载荷['messages'] if isinstance(载荷.get('messages'),(list,tuple)) else []
            回合=载荷['turn']
            绑定={'agent':智能体}
            本会话回合=开过的回合.get(智能体.session.id)
            if 本会话回合 is None:
                本会话回合=set()
                开过的回合[智能体.session.id]=本会话回合
            首次=回合 not in 本会话回合
            本会话回合.add(回合)
            提示=人的消息(消息们)
            块列=[]
            for 消息 in 提示:
                内容=消息['content'] if isinstance(消息.get('content'),(list,tuple)) else []
                块列.extend(内容)
            文本=块文本(块列)
            提交结果={'text':文本}
            #有人的消息才走 prompt.submit
            if len(提示)>0:
                提交者=None
                for 消息 in 提示:
                    名=模组提交.get(消息.get('id')) if isinstance(消息,dict) else None
                    if 名 is not None:
                        提交者=名
                        break
                for 消息 in 提示:
                    if isinstance(消息,dict):
                        模组提交.pop(消息.get('id'),None)
                输入={
                    'text':文本,
                    'wait':False,
                    'origin':{'kind':'composer'} if 提交者 is None else {'kind':'plugin','name':提交者},
                }
                def 提示核(事件:dict)->dict:
                    '没人改时交回原文，有上下文就带上'
                    核={'text':事件['text']}
                    if isinstance(事件,dict) and 'context' in 事件 and 事件['context'] is not None:
                        核['context']=事件['context']
                    return 核
                提交结果=收下提示提交(引擎.发起('prompt.submit',输入,提示核,{
                    'binding':绑定,
                }),文本)
                if isinstance(提交结果.get('drop'),str):
                    上下文.日志.信息('claude-code-mods：提示被丢掉：'+提交结果['drop'])
                    return {'kind':'reject'}#这一步不进模型
            #这一回合第一次步进才发 turn.start
            if 首次:
                开始入={'text':提交结果['text'],'turnId':str(回合)}
                开始入.update(智能体号(智能体))
                引擎.发起('turn.start',开始入,lambda 事件:{'turnId':事件['turnId']},{
                    'binding':绑定,
                })
            下游=下一步()
            if not isinstance(下游,dict) or 下游.get('kind')!='enter' or len(消息们)==0:
                return 下游
            上下文块=提交结果.get('context') if isinstance(提交结果.get('context'),list) else []
            if 提交结果.get('text')==文本 and len(上下文块)==0:
                return 下游
            if 提交结果.get('text')==文本:
                改过=list(提示)
            else:
                改过=改写提示文本(提示,提交结果['text'])
            if len(上下文块)>0:
                改过=附上上下文(改过,上下文块)
            对照=list(zip(提示,改过))#原消息到新消息，按身份
            换过=[]
            for 消息 in 下游.get('messages') or []:
                换成=消息
                for 原,新 in 对照:
                    if 消息 is 原:
                        换成=新
                        break
                换过.append(换成)
            下一份=dict(下游)
            下一份['messages']=换过
            return 下一份
        上下文.监听('agent/pre-step',步骤前)
        #工具执行前后各过一层钩子
        def 执行工具(派发对象:object,执行:工具执行,下一步:可调用)->object:
            'tool.call 包住真正的执行。没有钩子就直接往下，不画条带'
            引发者=调用来源.get(执行.调用号)#$.tool.call 只让更早的模组看见
            钩子=引擎.注册表.选择('tool.call',引发者)
            if len(钩子)==0:
                return 下一步()
            智能体=执行.智能体
            原始参数=记录(执行.参数)
            if not isinstance(原始参数,dict):
                原始参数={}
            else:#拷成普通字典，键顺序留着
                原始参数=dict(原始参数)
            模组名=别名.转到模组名(执行.工具名)
            输入=dict(原始参数)
            输入['tool']=模组名
            输入['tool_use_id']=执行.调用号
            输入.update(智能体号(智能体))
            记下的参数=json.dumps(原始参数,ensure_ascii=False,separators=(',',':'))
            底下盒={'结果':None}
            def 工具核(事件:object)->dict:
                '真正执行一次，再投影成钩子看见的结果'
                底下盒['结果']=下一步()
                return 工具调用结果来自(底下盒['结果'])
            def 校验下一步(事件:object,钩子条:object=None):
                '不许改工具名，也不许改已经记入日志的参数'
                if not isinstance(事件,dict):
                    raise 改写被拒错误('改写了 '+模组名+' 的参数；参数改写需要工具前输入改写机制（'+改写说明+'）')
                其余={}
                for 键,值 in 事件.items():
                    if 键 not in ('tool','tool_use_id','agentId'):
                        其余[键]=值
                if 事件.get('tool')!=模组名:
                    raise 改写被拒错误('把调用从 '+模组名+' 改到了 '+str(事件.get('tool'))+'；已记入日志的调用仍跑它点名的工具')
                if json.dumps(其余,ensure_ascii=False,separators=(',',':'))!=记下的参数:
                    raise 改写被拒错误('改写了 '+模组名+' 的参数；参数改写需要工具前输入改写机制（'+改写说明+'）')
            答案=引擎.发起已选('tool.call',钩子,引发者,输入,工具核,{
                'binding':{'agent':智能体},
                'validateNext':校验下一步,
            })
            if 智能体 is not None:
                重画(智能体.session.id)
            #拒绝、改失败位或改结果文本时，不再交回底层原样
            if isinstance(答案,dict) and 'deny' in 答案:#拒绝，null 也算给了
                拒绝=答案['deny']
                if 拒绝 is None:
                    return 模组代答(None,'MOD_DENIED','Error: null')
                拒绝文本=拒绝 if isinstance(拒绝,str) else str(拒绝)
                return 模组代答(拒绝文本,'MOD_DENIED','Error: '+拒绝文本)
            结果值=答案.get('result') if isinstance(答案,dict) else None
            if isinstance(结果值,str):
                文本=结果值
            else:
                编=编码json(结果值)
                文本=编 if isinstance(编,str) else ''
            底下=底下盒['结果']
            if 底下 is not None:
                映射=工具调用结果来自(底下)
                if 严格同(读取键(映射,'result'),读取键(答案,'result')) and 严格同(读取键(映射,'isError'),读取键(答案,'isError')):
                    return 底下
                if isinstance(答案,dict) and 答案.get('isError') is True and not (isinstance(底下,dict) and 底下.get('isError')):#成功被标成失败
                    return 模组代答(文本,'MOD_ANSWERED')
                替换表[执行.令牌]=文本#后执行时换内容
                return 底下
            if isinstance(答案,dict) and 答案.get('isError') is True:
                return 模组代答(文本,'MOD_ANSWERED')
            if 执行.工具名 in 模组工具:
                return {'isError':False,'value':文本,'content':[{'type':'text','text':文本}]}
            工具们=上下文.获取服务('tools',False)
            定义=None
            if 工具们 is not None:
                作用域=None if 智能体 is None else 上下文作用域标签.读取(智能体.ctx)
                定义=工具们.获取(执行.工具名,作用域)
            值=json值(答案.get('result') if isinstance(答案,dict) else None)
            if 定义 is not None and 值 is not None and len(模式校验工具.校验值(定义.输出模式,值))==0:#符合它自己的输出
                return {'isError':False,'value':值,'content':定义.渲染结果(执行,值)}
            return 模组代答(文本,'MOD_ANSWERED')
        上下文.监听('tools/execute',执行工具)
        def 工具结果(派发对象:object,执行:工具执行,结果:object=None):
            '没走到后执行的调用，也要把替换表里的条目清掉'
            替换表.pop(执行.令牌,None)
        上下文.监听('tools/result',工具结果)
        def 工具后(派发对象:object,执行:工具执行,结果:object,下一步:可调用)->object:
            '钩子换过文本时，接受的那一路改用这段文本。挡住的一路原样交回'
            if 执行.令牌 not in 替换表:
                return 下一步()
            替换=替换表.pop(执行.令牌)
            下游=下一步()
            if isinstance(下游,dict) and 下游.get('kind')=='block':
                return 下游
            出来={'kind':'accept','content':[{'type':'text','text':替换}]}
            if isinstance(下游,dict) and 'additionalContexts' in 下游 and 下游['additionalContexts'] is not None:
                出来['additionalContexts']=下游['additionalContexts']
            return 出来
        上下文.监听('tools/post-execute',工具后)
        #助手消息折进当前回合，结束时发 turn.complete
        def 会话事件(派发对象:object,会话:会话,事件:会话事件):
            '折合同一回合的助手消息，回合结束时在后台引发 turn.complete'
            if 事件.类型=='turn/start':
                数据=事件.数据 if isinstance(事件.数据,dict) else {}
                回合表[会话.id]={
                    'turn':数据.get('turn'),
                    'startedAt':现在毫秒(),
                    'answer':'',
                    'usage':None,
                }
                return
            if 事件.类型=='assistant/message':
                记录项=回合表.get(会话.id)
                if 记录项 is not None:
                    折助手(记录项,事件.数据)
                return
            #只有 turn/end 才发 turn.complete
            if 事件.类型!='turn/end':
                return
            数据=事件.数据 if isinstance(事件.数据,dict) else {}
            回合=数据.get('turn')
            原因=数据.get('reason') if isinstance(数据.get('reason'),dict) else {}
            本会话标记=开过的回合.get(会话.id)
            if 本会话标记 is not None:
                本会话标记.discard(回合)
            智能体=智能体来自(会话.id)
            if 智能体 is None:
                return
            记录项=回合表.get(会话.id)
            折好=记录项 if isinstance(记录项,dict) and 记录项.get('turn')==回合 else None#对得上才用
            种类=原因.get('kind')
            输入={
                'turnId':str(回合),
                'answer':'' if 折好 is None else 折好.get('answer') or '',
                'durationMs':0 if 折好 is None else 现在毫秒()-折好['startedAt'],
                'isAborted':种类=='aborted',
                'reason':'aborted' if 种类=='aborted' else ('error' if 种类=='error' else 'answer'),
            }
            输入.update(智能体号(智能体))
            if 折好 is not None and isinstance(折好.get('usage'),dict):
                输入['usage']=dict(折好['usage'])
            if 折好 is not None:
                回合表.pop(会话.id,None)
            def 完成():
                '引发 turn.complete。有文本就记到日志，然后重画'
                结果=引擎.发起('turn.complete',输入,lambda 事件:{'text':''},{
                    'binding':{'agent':智能体},
                })
                if isinstance(结果,dict) and isinstance(结果.get('text'),str) and len(结果['text'])>0:
                    上下文.日志.信息('claude-code-mods：'+结果['text'])
                重画(会话.id)
            分离.跟踪('turn.complete',完成)
        上下文.监听('session/event',会话事件)

    @property
    def 模组列表(自身)->list:
        '已加载的模组，按加载顺序'
        return 自身.引擎.注册表.列出()

    def 观看条带(自身,agent:object,signal:object)->object:
        '观看一条会话提示上方的条带：先给当前画面，之后每次重画给一次，直到条带关闭'
        return 自身.表面.观看(agent.session.id,signal)

    def 按下条带(自身,agent:object,generation:object,actionId:object)->dict:
        '按下当前画面里的一个按钮，跑它的 onPress，再交出新画面'
        return 自身.表面.按下(agent.session.id,generation,actionId)

    def 添加(自身,定义:dict)->可调用:
        '加载一份模组，放在此前所有模组的里面。名字不合法、重名，或 register 抛错，都让这次挂载失败'
        模组=自身.引擎.添加(定义)
        未服务=自身.引擎.注册表.未服务(模组,宿主引发事件)
        描述=自身.引擎.描述(模组)
        自身.所属上下文.日志.信息(
            'claude-code-mods：钩子模块 '+模组['name']+'@inline 已加载（层 user）；事件：'+(描述 if 描述 else '（无）')
        )
        if len(未服务)>0:
            列出=', '.join(json.dumps(事件,ensure_ascii=False) for 事件 in 未服务)
            哪句='那个事件' if len(未服务)==1 else '那些事件'
            自身.所属上下文.日志.警告(
                'claude-code-mods：'+模组['name']+'：on('+列出+') 已登记，但这个宿主从不引发'+哪句
            )
        def 卸下():
            '卸掉这份模组的钩子并取消它的定时器'
            自身.引擎.卸载(模组['name'])
        return 卸下

class claude代码_模组插件:
    '构造桥。配置缺省时按模式补齐'
    依赖=['workingDirectory']
    可选依赖=['agents']#按会话取智能体；缺了对应通道不登记
    Config=配置模式

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        配置值=自身.配置值
        if 配置值 is None:
            配置值=配置模式.校验数据(None)
        克劳德代码模组(自身.上下文,配置值)
