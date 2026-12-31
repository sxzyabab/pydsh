'测试用的模组套件：加载模组、在引擎底下登记桩、经钩子引发事件、挂上表面看它画什么。不需要会话、智能体或宿主服务'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import os
lazy from .元素 import 元素工具
lazy from .引擎 import 模组引擎,操作被拒错误

__all__=['模拟','创建模组测试套件']

默认引擎答案={
    'session.start':lambda 事件:{'cwd':事件['cwd']},
    'session.end':lambda 事件:{'sessionId':事件['sessionId']},
    'turn.start':lambda 事件:{'turnId':事件['turnId']},
    'turn.complete':lambda 事件:{'text':''},
    'prompt.submit':lambda 事件:{'text':事件['text'],**({} if 'context' not in 事件 else {'context':事件['context']})},
    'command.run':lambda 事件:{},
    'ui.render':lambda 事件:None,
}#没登记桩时，这些引擎事件的默认答案

默认操作答案={
    'ui.invalidate':lambda 美元,事件:{'value':None},
    'ui.open':lambda 美元,事件:{'value':{'id':事件['id'],'isPlaced':False}},#窗格没摆上
    'ui.close':lambda 美元,事件:{'value':None},
}#套件自己回答的 $ 调用

def 定义来自(模组:object)->object:
    '插件对象取 definition，本身就是定义则原样用'
    定义=getattr(模组,'definition',None)
    if isinstance(定义,dict):
        return 定义
    return 模组

class 模拟:
    '用内存回答一整组 $ 调用'
    @staticmethod
    def 存储(on:可调用,初始:dict|None=None)->dict:
        '用一张表回答 $.store。返回这张表，测试可以读模组存了什么'
        内存条目=dict(初始 or {})
        def 读取(美元:object,事件:dict)->dict:
            '按键读。没有则 value 为 None'
            return {'value':内存条目.get(事件['key'])}
        def 写入(美元:object,事件:dict)->dict:
            '按键写'
            内存条目[事件['key']]=事件.get('value')
            return {'value':None}
        def 删除(美元:object,事件:dict)->dict:
            '按键删'
            内存条目.pop(事件['key'],None)
            return {'value':None}
        def 键()->dict:
            '全部键'
            return {'value':list(内存条目)}
        on('store.get',读取)
        on('store.set',写入)
        on('store.delete',删除)
        on('store.keys',lambda 美元,事件:键())
        return 内存条目

    @staticmethod
    def 环境(on:可调用,变量:dict|None=None)->dict:
        '用固定变量回答 $.env.get，并记下 $.env.set。返回这张表'
        环境表=dict(变量 or {})
        def 读取(美元:object,事件:dict)->dict:
            '按名读。没有则 None'
            return {'value':环境表.get(事件['name'])}
        def 写入(美元:object,事件:dict)->dict:
            '按名写。可以写成 None'
            环境表[事件['name']]=事件.get('value')
            return {'value':None}
        on('env.get',读取)
        on('env.set',写入)
        return 环境表

    @staticmethod
    def 时钟(on:可调用,起始:int|float=0)->dict:
        '$.clock.now 读可改的时刻，$.clock.sleep 立刻把时刻往前拨'
        钟={'now':起始}
        def 前进(毫秒:int|float):
            '把 now 往前拨'
            钟['now']+=毫秒
        钟['advance']=前进#测试自己拨
        def 现在(美元:object,事件:object)->dict:
            '读 now'
            return {'value':钟['now']}
        def 睡眠(美元:object,事件:dict)->dict:
            '睡眠立刻完成，并把时刻拨过这段'
            钟['now']+=事件['ms']
            return {'value':None}
        on('clock.now',现在)
        on('clock.sleep',睡眠)
        return 钟

def 创建模组测试套件(选项:dict|None=None)->模组测试套件面:
    '加载模组并返回套件。每份模组的 register 已经跑过'
    if 选项 is None:
        选项={}
    报告=[]
    桩表={}
    绑定={}#测试没有智能体
    信号=None
    套件模组={'name':'claude-code-testing','version':None,'root':os.getcwd(),'options':{},'order':float('inf')}#排在最里面，只用来做 $
    def 操作桩(操作:str,桩:可调用)->可调用:
        '把桩包成引擎行为。桩要返回 { value } 或 { deny }'
        def 核心(输入:object,上下文:object)->object:
            '跑桩。拒绝变成操作被拒'
            答案=桩(引擎.接口(套件模组,None,绑定,信号),输入)
            if not isinstance(答案,dict):
                raise RuntimeError(操作+'：桩既没返回 { value } 也没返回 { deny }')
            if isinstance(答案.get('deny'),str):
                raise 操作被拒错误(答案['deny'])#引擎会变成调用失败
            if 'value' not in 答案:
                raise RuntimeError(操作+'：桩既没返回 { value } 也没返回 { deny }')
            return 答案['value']
        return 核心
    引擎=模组引擎({
        'ops':lambda 操作:None if (桩表.get(操作) or 默认操作答案.get(操作)) is None else 操作桩(操作,桩表.get(操作) or 默认操作答案[操作]),#桩优先，其次套件默认
        'stateKey':lambda 绑定: 'test',#测试只有一个状态键
        'budgetMs':选项.get('budgetMs',5000),#钩子时限，Claude Code 测试默认 5 秒
        'catchBudgetMs':1000,
        'report':lambda 行:报告.append(行),
    })
    #按链的顺序加载，同名选项以后者为准
    覆盖=选项.get('options') if isinstance(选项.get('options'),dict) else {}
    for 条目 in 选项.get('mods') or []:
        定义=定义来自(条目)
        合并=dict(定义.get('options') or {})
        再盖=覆盖.get(定义['name'])
        if isinstance(再盖,dict):
            合并.update(再盖)
        挂上=dict(定义)
        挂上['options']=合并
        引擎.添加(挂上)
    def 引发(事件:str,输入:object)->object:
        '经模组钩子引发。最底是桩、内置默认，或没有实现'
        def 核心(事件值:object)->object:
            '桩返回事件结果本身。没有桩就用默认表'
            桩=桩表.get(事件)
            if 桩 is not None:
                答案=桩(引擎.接口(套件模组,None,绑定,信号),事件值)
                if not isinstance(答案,(dict,list)):#null 和标量都不是结果；列表可以是一棵树
                    raise RuntimeError(事件+'：桩没有返回结果')
                return 答案
            回落=默认引擎答案.get(事件)
            if 回落 is None:
                raise RuntimeError('没有 '+事件+' 的实现')
            return 回落(事件值)
        return 引擎.发起(事件,输入,核心,{'binding':绑定,'signal':信号})
    次数={'n':0}
    def 调用工具(输入:dict)->object:
        '发一次 tool.call。没给调用号时用 test-序号，给了就用给的'
        次数['n']+=1
        入={'tool_use_id':'test-'+str(次数['n'])}
        入.update(输入)
        return 引发('tool.call',入)
    def 跑命令(输入:dict)->object:
        '发一次 command.run。来源固定是作曲器'
        入=dict(输入)
        入['origin']={'kind':'composer'}
        return 引发('command.run',入)
    挂过的表面=set()
    #每次读取都重新经 ui.render 画
    def 绘制(参数:dict)->object:
        '按挂载参数引发 ui.render，树不合法就失败'
        属性=dict(参数.get('props') or {})
        列数=属性['bodyColumns'] if isinstance(属性.get('bodyColumns'),(int,float)) and not isinstance(属性.get('bodyColumns'),bool) else 80#默认 80 列
        入={
            'component':参数['component'],
            'surface':参数['requestId'] if 参数.get('requestId') is not None else 参数['component'],
            'props':属性,
            'viewport':{'columns':列数},
        }
        if 参数.get('requestId') is not None:#窗格才有
            入['requestId']=参数['requestId']
        树=引发('ui.render',入)
        问题=元素工具.树问题(树)
        if 问题 is not None:
            raise RuntimeError('ui.render 返回的树没通过校验：'+问题)
        return 树
    def 挂上元素(元素:dict,重画:可调用)->dict:
        '一个找到的元素，以及测试对它能做的动作'
        def 按下():
            '跑 Button 的 onPress 并重画'
            回调=元素['props'].get('onPress') if isinstance(元素.get('props'),dict) else None
            if 元素.get('type')!='Button' or not callable(回调):
                raise RuntimeError('按下需要带 onPress 的 Button，不是 '+str(元素.get('type')))
            回调()
            重画()
        return {'element':元素,'type':元素['type'],'text':元素工具.渲染文本(元素),'press':按下}
    def 挂载(参数:dict)->dict:
        '挂上一块表面。每次读取都重新经 ui.render 画'
        键=参数['requestId'] if 参数.get('requestId') is not None else 参数['component']
        if 键 in 挂过的表面:#已经挂过
            raise RuntimeError('表面 '+str(键)+' 已经挂上')
        挂过的表面.add(键)
        def 重画()->object:
            '再画一次当前参数'
            return 绘制(参数)
        重画()#挂上时先画一次
        def 文本()->str:
            '顶层一行一块'
            return 元素工具.渲染文本(重画())
        def 查找(图案:dict)->dict|None:
            '第一个符合图案的元素。没有则 None'
            找到=元素工具.查找全部(重画(),图案)
            if len(找到)==0:
                return None
            return 挂上元素(找到[0],重画)
        def 查找们(图案:dict)->list:
            '全部符合图案的元素，按绘制顺序'
            return [挂上元素(元素,重画) for 元素 in 元素工具.查找全部(重画(),图案)]
        def 卸下():
            '卸掉这块表面'
            挂过的表面.discard(键)
        return {'tree':重画,'text':文本,'find':查找,'findAll':查找们,'unmount':卸下}
    美元={
        'tool':{'call':调用工具},
        'command':{'run':跑命令},
        'prompt':{'submit':lambda 输入:引发('prompt.submit',{'wait':False,'origin':{'kind':'composer'},**输入})},
        'session':{
            'start':lambda 输入=None:引发('session.start',{'cwd':os.getcwd(),'surface':None,'isInteractive':True,**(输入 or {})}),
            'end':lambda 输入=None:引发('session.end',{'reason':'other','sessionId':'test',**(输入 or {})}),
        },
        'turn':{
            'start':lambda 输入:引发('turn.start',{'text':'',**输入}),
            'complete':lambda 输入=None:引发('turn.complete',{'turnId':'1','answer':'','durationMs':0,'isAborted':False,'reason':'answer',**(输入 or {})}),
        },
        'ui':{'mount':挂载},
    }
    def 登记(事件:str,桩:可调用):
        '登记一个桩，回答这个事件，并压在所有模组底下'
        桩表[事件]=桩#后来的盖住先前的
    def 丢弃():
        '卸掉登记并关掉模组定时器'
        引擎.丢弃()
    return 模组测试套件面(登记,引发,美元,报告,lambda:引擎.注册表.列出(),丢弃)

class 模组测试套件面:
    '已加载的测试套件'
    def __init__(自身,登记:可调用,引发:可调用,美元:dict,报告:list,列出:可调用,丢弃:可调用):
        '各面在创建时已经接好'
        自身.on=登记
        自身.引发=引发
        自身.美元=美元
        自身.报告=报告#诊断，是同一张表
        自身._列出=列出
        自身.丢弃=丢弃

    @property
    def mods(自身)->list:
        '已加载模组，按链的顺序'
        return 自身._列出()
