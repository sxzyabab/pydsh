'本文件对应上游 sdk/protocol 的 types.ts：线协议方法与通知的载荷字段名。上游用接口闭住这些名字，Python 把它们记为字段名表，供阅读协议与核对线上报文'
__all__=[#仅中文公开名
    '初始化参数','初始化结果','会话提示参数','会话提示结果','会话查询参数','会话查询结果',
    '会话恢复参数','会话工作目录参数','会话工作目录设置参数','会话工作目录结果',
    'SDK运行状态','会话事件通知','会话状态通知','会话查询完成通知','子智能体启动通知','子智能体结束通知',
    'HarnessSdk通知映射','HarnessSdk请求映射',
]#公开面结束

初始化参数=(#进程级握手参数。可选键只在调用方给了值时才写进报文
    'cwd','provider','model','reasoningEffort','maxTokens','approvalRequests','capabilities',
)#握手请求字段
初始化结果=('serverInfo',)#握手成功只交回线稳定身份
会话提示参数=('sessionId','contentBlocks','timeZone')#timeZone 是 UTC 或 IANA 地区名，省略则由运行时采样自己的时区
会话提示结果=('messageId',)#持久入队回执，只证明准入，不表示回合结束
会话查询参数=('sessionId','contentBlocks','timeZone')#原生输入路由，与提示同形
会话查询结果=('kind','messageId','execution')#kind 是 prompt 或 command，两种结果只出现一种
会话恢复参数=('sessionId','permissionMode')#恢复已持久化会话，不排输入
会话工作目录参数=('sessionId',)#读有效工作目录
会话工作目录设置参数=('sessionId','path')#换有效工作目录，沙盒写边界随之改变
会话工作目录结果=('cwd',)#校验过的绝对目录
SDK运行状态=('ok','error')#部署映射后的运行结局
会话事件通知=('sessionId','event')#一条会话日志事件，记下即发出
会话状态通知=('sessionId','status')#status 是 idle 或 running
会话查询完成通知=('sessionId','commandId','finalResponse','finishReason')#原生命令及其带起的自动回合结束
子智能体启动通知=('parentSessionId','childSessionId')#运行内新建了子会话
子智能体结束通知=(#运行内子智能体收工；远端跑的不报
    'provider','agentId','parentSessionId','childSessionId','status','stopReason','lastAssistantMessage',
)#子智能体结束字段

HarnessSdk通知映射={#服务端到客户端的通知，键是线方法名
    'session.event':会话事件通知,#会话日志
    'session.status':会话状态通知,#整智能体状态
    'session.query.completed':会话查询完成通知,#原生命令结算
    'subagent.started':子智能体启动通知,#子会话出现
    'subagent.finished':子智能体结束通知,#子智能体收工
}#通知映射结束

HarnessSdk请求映射={#客户端到服务端的请求，键是线方法名
    'initialize':{'params':初始化参数,'result':初始化结果},#握手
    'session/prompt':{'params':会话提示参数,'result':会话提示结果},#排队提示
    'session/query':{'params':会话查询参数,'result':会话查询结果},#提示或原生命令路由
    'session/resume':{'params':会话恢复参数,'result':()},#恢复历史
    'session/working-directory/get':{'params':会话工作目录参数,'result':会话工作目录结果},#读目录
    'session/working-directory/set':{'params':会话工作目录设置参数,'result':会话工作目录结果},#换目录
    'shutdown':{'params':None,'result':()},#关闭，结果为空对象
}#请求映射结束
