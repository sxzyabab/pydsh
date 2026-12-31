'钩子收到的 $。除了 plugin 和 ui.resolve，每个方法都是更早的模组能看见的事件'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from .元素 import 元素工具
lazy from .值 import 值工具

__all__=['创建模组接口']

方法命名空间=frozenset([
    'ui','command','tool','prompt','session','state','store','clock','fs','process','http','env',
    'model','agent','config','settings','mcp','audio','telemetry','turn',
])#Claude Code 的 $ 有这些命名空间。plugin 是事实，不在这里

def 冻结命名空间(方法表:dict)->dict:
    '交还方法表'
    return 方法表

class 未实现成员:
    '命名空间里没实现的成员。调用时说明缺的是哪一个'
    def __init__(自身,命名空间名:str,已有:object,模组名:str):
        '已有是实现了的方法对象，没有则 None'
        自身._命名空间名=命名空间名
        自身._已有=已有
        自身._模组名=模组名
        自身._拒绝={}#同一个缺成员始终是同一个函数

    def __getattr__(自身,成员:str)->object:
        '已实现的原样给出；其余是一个调用就失败的函数'
        if 成员.startswith('_'):
            raise AttributeError(成员)
        已有=自身._已有
        if isinstance(已有,dict) and 成员 in 已有:
            return 已有[成员]
        if 成员 in 自身._拒绝:
            return 自身._拒绝[成员]
        def 拒绝(*位置参数:object,**关键字参数:object):
            '这个宿主没有该成员'
            raise RuntimeError(自身._模组名+'：没有 '+自身._命名空间名+'.'+成员+' 的实现')
        自身._拒绝[成员]=拒绝
        return 拒绝

class 模组美元:
    '$。读方法命名空间时包上一层，缺成员不会变成 AttributeError'
    def __init__(自身,宿主接口:object,模组名:str):
        '宿主接口是这个宿主实现了的部分'
        自身._宿主接口=宿主接口
        自身._模组名=模组名
        自身._缓存={}#每个命名空间包一次

    def __getattr__(自身,属性名:str)->object:
        'plugin 原样；方法命名空间包上未实现成员'
        if 属性名.startswith('_'):
            raise AttributeError(属性名)
        if 属性名 not in 方法命名空间:
            return getattr(自身._宿主接口,属性名)
        if 属性名 not in 自身._缓存:
            基=getattr(自身._宿主接口,属性名,None)
            自身._缓存[属性名]=未实现成员(属性名,基,自身._模组名)
        return 自身._缓存[属性名]

    def __setattr__(自身,属性名:str,字段值:object):
        '只允许写内部字段'
        if not 属性名.startswith('_'):
            raise AttributeError(属性名)
        object.__setattr__(自身,属性名,字段值)

def 创建模组接口(绑定:dict)->模组美元:
    '为一次钩子调用做出 $。等待 $ 时暂停预算，$.clock.sleep 除外'
    模组=绑定['mod']
    时钟=绑定['clock']#钩子外面则没有
    定时器=绑定['timers']

    def 调用(操作:str,输入:object)->object:
        '引发事件并等到答案。等待期间不计这条钩子的预算'
        if 时钟 is not None:
            时钟.暂停()
        try:
            return 绑定['invoke'](操作,输入)
        finally:
            if 时钟 is not None:
                时钟.恢复()

    def 发射(操作:str,输入:object):
        '日志一类调用。失败记一行，不抛回钩子'
        try:
            调用(操作,输入)
        except Exception as 错误:
            绑定['report'](模组['name']+'：$.'+操作+' 失败：'+值工具.消息(错误))

    插件=冻结命名空间({'name':模组['name'],'root':模组['root']})
    #界面、命令和工具。日志一类失败只记一行

    def 日志(文本:object,选项:dict|None=None):
        '$.ui.log'
        去向='transcript'#默认写进记录
        if isinstance(选项,dict) and 'to' in 选项 and 选项['to'] is not None:
            去向=选项['to']
        发射('ui.log',{'text':文本,'to':去向})

    def 提示条(文本:object,选项:dict|None=None):
        '$.ui.toast'
        载荷={'text':文本}
        if isinstance(选项,dict) and 'timeoutMs' in 选项 and 选项['timeoutMs'] is not None:
            载荷['timeoutMs']=选项['timeoutMs']
        发射('ui.toast',载荷)

    def 状态(文本:object):
        '$.ui.status'
        发射('ui.status',{'text':文本})#文本可以是 None

    def 作废(事件:object):
        '$.ui.invalidate'
        发射('ui.invalidate',{'event':事件})

    def 打开(窗格:object)->object:
        '$.ui.open'
        return 调用('ui.open',窗格)#这个宿主不放窗格

    def 关闭(窗格:dict)->object:
        '$.ui.close'
        return 调用('ui.close',{'id':窗格['id'],'origin':'plugin'})#带来源

    def 窗格列表()->object:
        '$.ui.panes'
        return 调用('ui.panes',{})

    def 询问(问题:object,选项:object=None)->object:
        '$.ui.ask。选项可以是字符串列表，或带 options 的对象'
        if isinstance(选项,(list,tuple)):
            归一={'options':list(选项)}
        elif isinstance(选项,dict):
            归一=dict(选项)
        else:
            归一={}
        载荷={'question':问题}
        载荷.update(归一)
        return 调用('ui.ask',载荷)

    def 解析(事件:object=None)->dict:
        '元素构造器。不是事件'
        return 元素工具.界面元素()

    界面=冻结命名空间({
        'log':日志,'toast':提示条,'status':状态,'invalidate':作废,
        'open':打开,'close':关闭,'panes':窗格列表,'ask':询问,'resolve':解析,
    })

    def 登记命令(命令:object)->object:
        '$.command.register'
        return 调用('command.register',命令)

    def 运行命令(输入:object)->object:
        '$.command.run'
        参数=输入['args'] if isinstance(输入,dict) and 'args' in 输入 and 输入['args'] is not None else ''#缺席当空串
        return 调用('command.run',{'command':输入['command'],'args':参数})

    def 列出命令()->object:
        '$.command.list'
        return 调用('command.list',{})

    命令=冻结命名空间({'register':登记命令,'run':运行命令,'list':列出命令})

    def 登记工具(工具:object)->object:
        '$.tool.register'
        return 调用('tool.register',工具)

    def 调用工具(输入:object)->object:
        '$.tool.call'
        return 调用('tool.call',输入)#参数和 tool 在同一层

    def 列出工具()->object:
        '$.tool.list'
        return 调用('tool.list',{})

    工具=冻结命名空间({'register':登记工具,'call':调用工具,'list':列出工具})

    def 提交提示(输入:dict)->object:
        '$.prompt.submit'
        return 调用('prompt.submit',{'text':输入['text'],'asUser':输入.get('asUser') is True})#是否当成用户自己的话

    提示=冻结命名空间({'submit':提交提示})

    #会话、状态、存储和时钟
    def 会话号()->object:
        '$.session.id'
        return 调用('session.id',{})

    def 工作目录()->object:
        '$.session.cwd'
        return 调用('session.cwd',{})

    def 根目录()->object:
        '$.session.root'
        return 调用('session.root',{})

    def 模型()->object:
        '$.session.model'
        return 调用('session.model',{})

    def 回合数()->object:
        '$.session.turns'
        return 调用('session.turns',{})

    def 消息列表()->object:
        '$.session.messages'
        return 调用('session.messages',{})

    def 用量()->object:
        '$.session.usage'
        return 调用('session.usage',{})

    def 版本()->object:
        '$.session.version'
        return 调用('session.version',{})

    会话=冻结命名空间({
        'id':会话号,'cwd':工作目录,'root':根目录,'model':模型,'turns':回合数,
        'messages':消息列表,'usage':用量,'version':版本,
    })

    def 读状态(引用:dict)->object:
        '$.state.get'
        return 调用('state.get',{'plugin':引用['plugin'],'key':引用['key']})

    def 写状态(引用:dict,状态值:object)->object:
        '$.state.set'
        return 调用('state.set',{'plugin':引用['plugin'],'key':引用['key'],'value':状态值})

    状态空间=冻结命名空间({'get':读状态,'set':写状态})

    def 读存储(存储键名:object)->object:
        '$.store.get'
        return 调用('store.get',{'key':存储键名})

    def 写存储(存储键名:object,存储值:object)->object:
        '$.store.set'
        return 调用('store.set',{'key':存储键名,'value':存储值})

    def 删存储(存储键名:object)->object:
        '$.store.delete'
        return 调用('store.delete',{'key':存储键名})

    def 存储键()->object:
        '$.store.keys'
        return 调用('store.keys',{})

    存储=冻结命名空间({'get':读存储,'set':写存储,'delete':删存储,'keys':存储键})

    def 现在()->object:
        '$.clock.now'
        return 调用('clock.now',{})

    def 睡眠(毫秒:object)->object:
        '$.clock.sleep 算作钩子自己的时间，所以不停表'
        return 绑定['invoke']('clock.sleep',{'ms':毫秒})

    def 之后(毫秒:object,函数:可调用)->object:
        '$.clock.after'
        return 定时器.之后(毫秒,函数)

    def 每隔(毫秒:object,函数:可调用)->object:
        '$.clock.every'
        return 定时器.每隔(毫秒,函数)

    时钟空间=冻结命名空间({'now':现在,'sleep':睡眠,'after':之后,'every':每隔})

    #文件、进程、请求和环境
    def 读文件(路径:object)->object:
        '$.fs.read'
        return 调用('fs.read',{'path':路径,'as':'text'})

    def 写文件(路径:object,文本:object)->object:
        '$.fs.write'
        return 调用('fs.write',{'path':路径,'text':文本})

    def 列文件(路径:object=None)->object:
        '$.fs.list'
        return 调用('fs.list',{'path':'.' if 路径 is None else 路径})#缺席是当前目录

    def 存在(路径:object)->object:
        '$.fs.exists'
        return 调用('fs.exists',{'path':路径})

    def 文件状态(路径:object)->object:
        '$.fs.stat'
        return 调用('fs.stat',{'path':路径,'resolve':True})#跟随链接

    文件=冻结命名空间({'read':读文件,'write':写文件,'list':列文件,'exists':存在,'stat':文件状态})

    def 运行进程(参数列表:object,初始:object=None)->object:
        '$.process.run'
        载荷={'argv':参数列表}
        if 初始 is not None:
            载荷['init']=初始
        return 调用('process.run',载荷)

    进程=冻结命名空间({'run':运行进程})

    def 请求(地址:object,初始:object=None)->object:
        '$.http.fetch'
        载荷={'url':地址}
        if 初始 is not None:
            载荷['init']=初始
        return 调用('http.fetch',载荷)

    网络=冻结命名空间({'fetch':请求})

    def 读环境(名字:object)->object:
        '$.env.get'
        return 调用('env.get',{'name':名字})

    def 写环境(名字:object,环境值:object)->object:
        '$.env.set'
        载荷={'name':名字}
        if 环境值 is not None:#删除时不带 value
            载荷['value']=环境值
        return 调用('env.set',载荷)

    环境=冻结命名空间({'get':读环境,'set':写环境})

    #缺成员由模组美元补成调用即失败
    宿主接口=type('宿主接口',(),{})()
    宿主接口.plugin=插件
    宿主接口.ui=界面
    宿主接口.command=命令
    宿主接口.tool=工具
    宿主接口.prompt=提示
    宿主接口.session=会话
    宿主接口.state=状态空间
    宿主接口.store=存储
    宿主接口.clock=时钟空间
    宿主接口.fs=文件
    宿主接口.process=进程
    宿主接口.http=网络
    宿主接口.env=环境
    return 模组美元(宿主接口,模组['name'])
