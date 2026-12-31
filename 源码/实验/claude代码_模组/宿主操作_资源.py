'$.session.*、$.store.*、$.fs.*、$.process.run、$.http.fetch 与 $.env.*'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import json,os,urllib.error,urllib.request
lazy from ...工具.线程调度 import 线程调度器
lazy from ...基础设施.通用工具 import 是否有限数
lazy from .值 import 值工具
lazy from .宿主值 import 宿主值工具
lazy from ...文件系统.文件系统 import 解析选项
lazy from ...子进程.子进程 import 启动规格,三路输入输出,收集模式,进程环境
if 仅类型检查:
    from .宿主环境 import 宿主操作环境

__all__=['模组接口版本','文件最大字节','存储最大字节','请求最大字节','创建会话与资源操作']

模组接口版本={'version':'claude-code-mods/0.1','engine':'deepseek-harness'}#$.session.version
文件最大字节=4*1024*1024#$.fs.read 与 $.fs.write
存储最大字节=4*1024*1024#一个插件的 $.store
进程输出最大字节=1024*1024#stdout 或 stderr
请求最大字节=4*1024*1024#$.http.fetch 正文

def 创建会话与资源操作(环境:宿主操作环境)->dict:
    '会话事实、存储、文件、进程、HTTP 与环境变量。环境是宿主操作环境'
    别名=环境.别名
    上下文=环境.上下文

    def 会话号(输入:object,操作上下文:dict)->str:
        '$.session.id'
        return 环境.要求智能体(操作上下文,'session.id').session.id

    def 会话目录(输入:object,操作上下文:dict)->object:
        '$.session.cwd'
        智能体=环境.要求智能体(操作上下文,'session.cwd')
        return 环境.目录服务().get(智能体.session)

    def 会话根(输入:object,操作上下文:dict)->str:
        '$.session.root'
        会话头=环境.要求智能体(操作上下文,'session.root').session.header
        if isinstance(会话头,dict) and isinstance(会话头.get('cwd'),str) and 会话头['cwd']!='':
            return 会话头['cwd']
        return os.getcwd()#否则进程当前目录

    def 会话模型(输入:object,操作上下文:dict)->str:
        '$.session.model'
        智能体=环境.要求智能体(操作上下文,'session.model')
        请求头对象=智能体.session.请求头()
        if isinstance(请求头对象,dict) and isinstance(请求头对象.get('config'),dict):
            模型=请求头对象['config'].get('model')
            if isinstance(模型,str) and 模型!='':
                return 模型
        选项表=智能体.options if isinstance(getattr(智能体,'options',None),dict) else {}
        模型=选项表.get('model')#请求头没有模型时回落到智能体选项
        return 模型 if isinstance(模型,str) else ''

    def 会话回合(输入:object,操作上下文:dict)->object:
        '$.session.turns'
        智能体=环境.要求智能体(操作上下文,'session.turns')
        边界=环境.投影(智能体.session,'turnBoundary')
        if not isinstance(边界,dict) or 'lastTurn' not in 边界:
            raise RuntimeError('$.session.turns 需要 turnBoundary 投影，这次部署没有装上')
        return 边界['lastTurn']

    def 会话消息(输入:object,操作上下文:dict)->list:
        '$.session.messages'
        智能体=环境.要求智能体(操作上下文,'session.messages')
        return 宿主值工具.会话消息列表(智能体.session.派生消息(),别名)

    def 会话用量(输入:object,操作上下文:dict)->dict:
        '$.session.usage'
        智能体=环境.要求智能体(操作上下文,'session.usage')
        压力=环境.投影(智能体.session,'contextPressure')
        令牌=压力.get('pressureTokens') if isinstance(压力,dict) else None
        窗口=压力.get('contextWindow') if isinstance(压力,dict) and isinstance(压力.get('contextWindow'),(int,float)) and not isinstance(压力.get('contextWindow'),bool) else 0
        上下文用量={}
        if isinstance(令牌,(int,float)) and not isinstance(令牌,bool):
            上下文用量['tokens']=令牌
        上下文用量['window']=窗口
        if isinstance(令牌,(int,float)) and not isinstance(令牌,bool) and 窗口!=0:
            上下文用量['percent']=round((令牌/窗口)*100)
        return {'startedAt':智能体.session.header['createdAt'],'context':上下文用量,'rateLimits':[]}

    def 版本(输入:object,操作上下文:dict)->dict:
        '$.session.version'
        return 模组接口版本

    def 读存储(输入:object,操作上下文:dict)->object|None:
        '$.store.get'
        表=环境.存储()['store']
        插件存储=表.get(操作上下文['mod']['name'])
        存储键名=值工具.要求字符串(值工具.记录(输入).get('key'),'$.store.get key')
        if not isinstance(插件存储,dict) or 存储键名 not in 插件存储:
            return None
        return 插件存储[存储键名]

    def 写存储(输入:object,操作上下文:dict):
        '$.store.set'
        字段=值工具.记录(输入)
        键名=值工具.要求字符串(字段.get('key'),'$.store.set key')
        模组名=操作上下文['mod']['name']
        def 写入():
            '读改写'
            表=环境.存储()['store']
            插件存储=表.get(模组名)
            下一份=dict(插件存储) if isinstance(插件存储,dict) else {}
            下一份[键名]=字段.get('value')
            编码=值工具.编码json(下一份)
            if 编码 is None or len(编码.encode('utf-8'))>存储最大字节:#太大或带不走
                raise RuntimeError('$.store.set：'+模组名+' 的存储会超过 '+str(存储最大字节)+' 字节的 JSON')
            表[模组名]=json.loads(编码)#存 JSON 能带走的值
        环境.串行存储(模组名,写入)

    def 删存储(输入:object,操作上下文:dict):
        '$.store.delete'
        键名=值工具.要求字符串(值工具.记录(输入).get('key'),'$.store.delete key')
        模组名=操作上下文['mod']['name']
        def 写入():
            '删掉一个键'
            表=环境.存储()['store']
            插件存储=表.get(模组名)
            if not isinstance(插件存储,dict) or 键名 not in 插件存储:
                return
            剩余=dict(插件存储)
            del 剩余[键名]
            表[模组名]=剩余
        环境.串行存储(模组名,写入)

    def 存储键(输入:object,操作上下文:dict)->list:
        '$.store.keys'
        插件存储=环境.存储()['store'].get(操作上下文['mod']['name'])
        if not isinstance(插件存储,dict):
            return []
        return list(插件存储.keys())

    def 读文件(输入:object,操作上下文:dict)->str:
        '$.fs.read'
        路径=值工具.要求字符串(值工具.记录(输入).get('path'),'$.fs.read path')
        解析后=环境.目标(路径,操作上下文['binding'].get('agent'))
        信息=环境.文件系统().状态(解析后)
        if 信息 is not None and 信息.大小 is not None and 信息.大小>文件最大字节:
            raise RuntimeError('$.fs.read：'+路径+' 大于 '+str(文件最大字节)+' 字节')
        return 环境.文件系统().读取文本(解析后)

    def 写文件(输入:object,操作上下文:dict):
        '$.fs.write'
        字段=值工具.记录(输入)
        正文=值工具.要求字符串(字段.get('text'),'$.fs.write text')
        if len(正文.encode('utf-8'))>文件最大字节:
            raise RuntimeError('$.fs.write：内容大于 '+str(文件最大字节)+' 字节')
        路径=值工具.要求字符串(字段.get('path'),'$.fs.write path')
        解析后=环境.目标(路径,操作上下文['binding'].get('agent'))
        环境.文件系统().写文本(解析后,正文,None)

    def 列目录(输入:object,操作上下文:dict)->list:
        '$.fs.list。链接一律报不是链接'
        路径=值工具.要求字符串(值工具.记录(输入).get('path'),'$.fs.list path')
        解析后=环境.目标(路径,操作上下文['binding'].get('agent'))
        各项=环境.文件系统().列目录(解析后)
        结果=[]
        for 目录项 in 各项:
            结果.append({'name':目录项.名称,'kind':宿主值工具.种类名(目录项.类型),'size':宿主值工具.尺寸(目录项),'isLink':False})
        return 结果

    def 存在文件(输入:object,操作上下文:dict)->bool:
        '$.fs.exists'
        路径=值工具.要求字符串(值工具.记录(输入).get('path'),'$.fs.exists path')
        解析后=环境.目标(路径,操作上下文['binding'].get('agent'))
        return 环境.文件系统().状态(解析后) is not None

    def 文件状态(输入:object,操作上下文:dict)->dict:
        '$.fs.stat。链接报告它指向的目标，mtimeMs 恒为 0'
        路径=值工具.要求字符串(值工具.记录(输入).get('path'),'$.fs.stat path')
        目录=环境.当前目录(操作上下文['binding'].get('agent'))
        信息=环境.文件系统().链接状态(路径,解析选项(目录))#不跟随末段
        if 信息 is None:
            raise RuntimeError('$.fs.stat：'+路径+' 不存在')
        if 信息.类型!='symlink':
            return {'kind':宿主值工具.种类名(信息.类型),'size':宿主值工具.尺寸(信息),'mtimeMs':0,'isLink':False}
        解析后=环境.文件系统().解析(路径,解析选项(目录))
        跟随=环境.文件系统().状态(解析后)
        类型='other' if 跟随 is None else 跟随.类型#悬空算 other
        return {'kind':宿主值工具.种类名(类型),'size':宿主值工具.尺寸(跟随),'mtimeMs':0,'isLink':True}

    def 运行进程(输入:object,操作上下文:dict)->dict:
        '$.process.run。不经壳，收集输出'
        子进程=环境.获取服务('subprocess')
        if 子进程 is None:
            raise RuntimeError('$.process.run 需要子进程服务，这次部署没有装上')
        字段=值工具.记录(输入)
        参数列表=字段.get('argv')
        if not isinstance(参数列表,(list,tuple)) or len(参数列表)==0 or not all(isinstance(参数项,str) for 参数项 in 参数列表):
            raise TypeError('$.process.run 需要非空的字符串 argv 列表')
        设置=值工具.记录(字段.get('init'))
        超时=设置['timeoutMs'] if 是否有限数(设置.get('timeoutMs')) else 环境.选项['processTimeoutMs']
        if isinstance(设置.get('cwd'),str):
            目录=设置['cwd']
        else:
            会话目录=环境.当前目录(操作上下文['binding'].get('agent'))
            目录=会话目录 if isinstance(会话目录,str) else os.getcwd()
        变量=None
        if isinstance(设置.get('env'),dict):
            变量={}
            for 环境名,环境值 in 设置['env'].items():
                if not isinstance(环境名,str) or not isinstance(环境值,str):
                    raise TypeError('$.process.run 的 env 必须是字符串到字符串')
                变量[环境名]=环境值
        程序=参数列表[0]
        超时了=None
        def 到期():
            '墙钟到点时记下超时'
            nonlocal 超时了
            超时了=RuntimeError('$.process.run：'+程序+' 没在 '+str(超时)+' 毫秒内退出')
        #到点只记超时，等退出事实写下再决定抛不抛
        定时=线程调度器.排期(超时,到期)
        try:
            环境=None if 变量 is None else 进程环境.从原始(变量)
            句柄=子进程.启动(启动规格(
                tuple(参数列表),
                目录,
                三路输入输出('ignore',收集模式(进程输出最大字节),收集模式(进程输出最大字节)),
                1000,#宽限
                环境,
            ))
            句柄.完成.wait()#等退出事实写下
            结局=句柄.退出事实[0]
        finally:
            定时()
        if 超时了 is not None:
            raise 超时了
        if 结局 is None or 结局.退出码 is None:#被信号杀掉
            信号名=None if 结局 is None else 结局.信号
            raise RuntimeError('$.process.run：'+程序+' 被信号 '+str(信号名)+' 终止')
        return {'exitCode':结局.退出码,'stdout':宿主值工具.读取输出(句柄.收集.标准输出),'stderr':宿主值工具.读取输出(句柄.收集.标准错误)}

    def 请求(输入:object,操作上下文:dict)->dict:
        '$.http.fetch。4xx 和 5xx 也是响应，不抛错'
        字段=值工具.记录(输入)
        设置=值工具.记录(字段.get('init'))
        超时=设置['timeoutMs'] if 是否有限数(设置.get('timeoutMs')) else 环境.选项['processTimeoutMs']
        地址=值工具.要求字符串(字段.get('url'),'$.http.fetch url')
        原始头=设置.get('headers') if isinstance(设置.get('headers'),dict) else {}
        请求头={}
        for 头名,头值 in 原始头.items():
            if isinstance(头名,str) and isinstance(头值,str):
                请求头[头名]=头值
        数据=None
        if isinstance(设置.get('body'),str):
            数据=设置['body'].encode('utf-8')
        方法=设置['method'] if isinstance(设置.get('method'),str) else None
        请求对象=urllib.request.Request(地址,data=数据,headers=请求头,method=方法)
        try:
            响应=urllib.request.urlopen(请求对象,timeout=超时/1000)
        except urllib.error.HTTPError as 错误响应:#4xx 5xx 仍是响应
            响应=错误响应
        except urllib.error.URLError as 错误:
            raise RuntimeError('$.http.fetch 失败：'+值工具.消息(getattr(错误,'reason',错误))) from 错误
        状态码=getattr(响应,'status',None)
        if 状态码 is None:#HTTPError 用 code
            状态码=响应.code
        响应头={}
        for 头名,头值 in 响应.headers.items():
            响应头[str(头名).lower()]=头值#后写覆盖
        响应片段=[]
        总量=0
        #按块读，超过上限就拒绝
        while True:
            片=响应.read(65536)
            if not 片:
                break
            总量+=len(片)
            if 总量>请求最大字节:
                raise RuntimeError('$.http.fetch：响应体大于 '+str(请求最大字节)+' 字节')
            响应片段.append(片)
        正文=b''.join(响应片段).decode('utf-8','replace')
        return {'status':状态码,'ok':200<=状态码<400,'headers':响应头,'text':正文}

    def 读环境(输入:object,操作上下文:dict)->str|None:
        '$.env.get'
        名字=值工具.要求字符串(值工具.记录(输入).get('name'),'$.env.get name')
        if 名字 in os.environ:
            return os.environ[名字]
        return None

    def 写环境(输入:object,操作上下文:dict):
        '$.env.set。不带 value 就删掉'
        字段=值工具.记录(输入)
        环境名=值工具.要求字符串(字段.get('name'),'$.env.set name')
        if 'value' not in 字段 or 字段.get('value') is None:
            if 环境名 in os.environ:
                del os.environ[环境名]
            return None
        os.environ[环境名]=值工具.要求字符串(字段.get('value'),'$.env.set value')
        return None

    return {
        'session.id':会话号,
        'session.cwd':会话目录,
        'session.root':会话根,
        'session.model':会话模型,
        'session.turns':会话回合,
        'session.messages':会话消息,
        'session.usage':会话用量,
        'session.version':版本,
        'store.get':读存储,
        'store.set':写存储,
        'store.delete':删存储,
        'store.keys':存储键,
        'fs.read':读文件,
        'fs.write':写文件,
        'fs.list':列目录,
        'fs.exists':存在文件,
        'fs.stat':文件状态,
        'process.run':运行进程,
        'http.fetch':请求,
        'env.get':读环境,
        'env.set':写环境,
    }
