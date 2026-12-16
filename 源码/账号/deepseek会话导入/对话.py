'把一段导出的 DeepSeek 对话树变成一份会话的种子日志'
import json
from ...会话.会话标题 import 归一化会话标题
from .格式 import 解析导出时间,解析已知片段
from .工具片段 import 打开调用,搜索调用,失败,工具结果,合成文件引用,非空,四舍五入毫秒
from .异常 import 导出对话错误
__all__=['选择分支','消息时间','转换对话','转换结果','导入模型来源']

导入模型来源={'provider':'deepseek-chat-export','model':'deepseek-chat-export'}
未完成状态码={
    'FAILED':'DEEPSEEK_EXPORT_FAILED',
    'TIMEOUT':'DEEPSEEK_EXPORT_TIMEOUT',
    'CONTEXT_LENGTH_EXCEEDED':'DEEPSEEK_EXPORT_CONTEXT_LENGTH_EXCEEDED',
    'INCOMPLETE':'DEEPSEEK_EXPORT_INCOMPLETE',
    'WIP':'DEEPSEEK_EXPORT_WIP',
}

class 转换结果:
    '一段已经换成种子日志的对话'
    def __init__(自身,标题,创建于,事件):
        '标题归一后为空就是没有标题。事件从 seq 0 连续，不带 session/end-seed'
        自身.标题=标题
        自身.创建于=创建于
        自身.事件=事件

class 回复步骤:
    '回复里的一步。阶段号只在这一步里出现过工具片段时才有'
    def __init__(自身):
        '空步，等片段往里填'
        自身.内容=[]
        自身.调用=[]
        自身.耗时毫秒=0
        自身.阶段=None

class 日志建造:
    '按连续 seq 和不倒退的时间攒种子事件'
    def __init__(自身,选项):
        '选项提供标识和已保存的图片引用'
        自身.选项=选项
        自身.事件=[]
        自身.时刻=0

    def 添加(自身,事件):
        '补上 seq 和时间，返回这条的 seq'
        序号=len(自身.事件)
        完整=dict(事件)
        完整['seq']=序号
        完整['time']=自身.时刻
        自身.事件.append(完整)
        return 序号

    def 来到(自身,时刻):
        '时间只向前走'
        if 时刻>自身.时刻:
            自身.时刻=时刻

    def 标识(自身):
        '向调用方要一个新标识'
        return 自身.选项.生成标识()

    def 一轮(自身,轮次,用户,回复):
        '写入一轮。没有回复、被模板替换或没有可导入内容时，这一轮以错误结束'
        自身.来到(消息时间(用户))
        自身.添加({'type':'turn/start','data':{'turn':轮次}})
        步骤号=1
        自身.添加({'type':'step/start','data':{'turn':轮次,'step':步骤号}})
        if 轮次==1:
            #空的系统头占住表面节点 0，恢复时智能体替换它，而不是在导入历史后面再追加一条系统消息
            头={
                'id':自身.标识(),
                'role':'system',
                'content':[],
                'source':{'kind':'system-prompt'},
            }
            自身.添加({
                'type':'system/message',
                'data':{'turn':轮次,'step':步骤号,'message':头},
                'surfaceOp':'append',
            })
        自身.添加({'type':'user/message','data':自身.用户消息(用户),'surfaceOp':'append'})
        if 回复 is None:
            自身.结束轮(轮次,步骤号,失败('DEEPSEEK_EXPORT_NO_REPLY','导出里没有这条消息的回复。'))
            return
        自身.来到(消息时间(回复))
        步骤,模板=自身.回复步骤(回复)
        排除=排除的回复(回复,模板,len(步骤))
        if 排除 is not None:
            自身.结束轮(轮次,步骤号,{'kind':'error','error':排除})
            return
        位置=0
        for 一步 in 步骤:
            if 位置>0:
                步骤号=步骤号+1
                自身.添加({'type':'step/start','data':{'turn':轮次,'step':步骤号}})
            自身.时刻=自身.时刻+一步.耗时毫秒
            内容=list(一步.内容)
            for 调用 in 一步.调用:
                内容.append(调用.块)
            自身.添加({
                'type':'assistant/message',
                'data':{
                    'turn':轮次,
                    'step':步骤号,
                    'message':助手消息(自身.标识(),内容),
                    'stream':[],
                },
                'surfaceOp':'append',
            })
            调用序号=[]
            for 调用 in 一步.调用:
                调用序号.append(自身.添加({
                    'type':'tool/call',
                    'data':{
                        'turn':轮次,
                        'step':步骤号,
                        'callId':调用.块['id'],
                        'name':调用.块['name'],
                        'arguments':调用.块['arguments'],
                    },
                }))
            下标=0
            for 调用 in 一步.调用:
                数据={'turn':轮次,'step':步骤号,'message':工具结果(自身.标识(),调用)}
                if 调用.元 is not None:
                    数据['meta']=调用.元
                自身.添加({
                    'type':'tool/result',
                    'data':数据,
                    'surfaceOp':'append',
                    'sourceEventSeqs':[调用序号[下标]],
                })
                下标=下标+1
            if 位置<len(步骤)-1:
                自身.添加({'type':'step/end','data':{'turn':轮次,'step':步骤号}})
            位置=位置+1
        自身.结束轮(轮次,步骤号,{'kind':'completed'})

    def 结束轮(自身,轮次,步骤号,原因):
        '关上当前步和这一轮'
        自身.添加({'type':'step/end','data':{'turn':轮次,'step':步骤号}})
        自身.添加({'type':'turn/end','data':{'turn':轮次,'reason':原因}})

    def 用户消息(自身,消息):
        '用户文本和文件。没有任何内容时留一块空文本，行还能画出来'
        附件=[]
        行=[]
        for 片段 in 片段们(消息):
            if 片段.类型=='REQUEST':
                行.append(片段.内容)
            elif 片段.类型=='FILE':
                for 文件 in 片段.文件:
                    图片=None
                    if 文件.是图片 and 自身.选项.图片 is not None:
                        图片=自身.选项.图片.get(文件.标识)
                    if 图片 is None:
                        附件.append({'type':'file','attachment':合成文件引用(文件)})
                    else:
                        附件.append({'type':'image','attachment':图片})
        文本='\n'.join(行)
        if len(文本.strip())>0:
            内容=附件+[{'type':'text','text':文本}]
        elif len(附件)>0:
            内容=附件
        else:
            内容=[{'type':'text','text':''}]
        return {'id':自身.标识(),'role':'user','content':内容,'source':{'kind':'user'}}

    def 回复步骤(自身,回复):
        '按阶段和工具调用把回复拆成多步，并记下第一条服务端模板'
        步骤=[]
        模板=None
        当前=回复步骤()

        def 推进一步():
            '当前步里有字或有调用才收下'
            if len(当前.内容)==0 and len(当前.调用)==0:
                return
            步骤.append(当前)

        def 追加内容(块):
            '工具调用之后的文本另起一步'
            nonlocal 当前
            if len(当前.调用)>0:
                推进一步()
                当前=回复步骤()
            当前.内容.append(块)

        def 追加调用(调用,阶段):
            '阶段变了就另起一步。只有调用带阶段'
            nonlocal 当前
            if 阶段 is not None:
                if 当前.阶段 is not None and 阶段!=当前.阶段:
                    推进一步()
                    当前=回复步骤()
                当前.阶段=阶段
            当前.调用.append(调用)

        #思考和回答进内容，搜索和打开进调用，模板只留第一份
        for 片段 in 片段们(回复):
            if 片段.类型=='THINK':
                if len(片段.内容)>0:
                    追加内容({'type':'reasoning','text':片段.内容})
                秒=0 if 片段.耗时秒 is None else 片段.耗时秒
                当前.耗时毫秒=当前.耗时毫秒+四舍五入毫秒(秒)
            elif 片段.类型=='RESPONSE':
                if len(片段.内容)>0:
                    追加内容({'type':'text','text':片段.内容})
            elif 片段.类型=='TOOL_SEARCH':
                if 片段.状态=='WIP':
                    continue
                调用=搜索调用(自身.标识(),片段)
                if 调用 is not None:
                    追加调用(调用,片段.阶段标识)
            elif 片段.类型=='TOOL_OPEN':
                网址=非空(片段.网址)
                #没有地址的记录是导出写在真正打开旁边的阶段标记，不回放
                if 片段.状态=='WIP' or 网址 is None:
                    continue
                追加调用(打开调用(自身.标识(),片段,网址),片段.阶段标识)
            elif 片段.类型=='READ_LINK':
                文本=链接行(片段.结果)
                if 文本 is not None:
                    追加内容({'type':'text','text':文本})
            elif 片段.类型=='TEMPLATE_RESPONSE':
                if 模板 is None:
                    模板=片段.内容
        推进一步()
        return 步骤,模板

class 转换选项:
    '让转换可重复的输入'
    def __init__(自身,生成标识,最大标题字节,图片=None):
        '图片按导出文件标识索引。没有就全部变成合成文件卡片'
        自身.生成标识=生成标识
        自身.最大标题字节=最大标题字节
        自身.图片=图片

def 选择分支(文件):
    '从根走到 current_message_id。这个字段空着或对不上时走到标识最大的那条'
    按标识={}
    最新=None
    for 消息 in 文件.消息:
        if 消息.标识 in 按标识:
            raise 导出对话错误('消息标识 '+str(消息.标识)+' 重复')
        按标识[消息.标识]=消息
        if 最新 is None or 消息.标识>最新.标识:
            最新=消息
    if 最新 is None:
        raise 导出对话错误('对话里没有消息')
    选中=None
    if 文件.当前消息标识 is not None and 文件.当前消息标识 in 按标识:
        选中=按标识[文件.当前消息标识]
    链=[]
    消息=选中 if 选中 is not None else 最新
    while True:
        if len(链)==len(按标识):
            raise 导出对话错误('消息 '+str(消息.标识)+' 处在父节点环里')
        链.append(消息)
        if 消息.父标识 is None:
            链.reverse()
            return 链
        if 消息.父标识 not in 按标识:
            raise 导出对话错误('消息的父节点 '+str(消息.父标识)+' 不存在')
        消息=按标识[消息.父标识]

def 消息时间(消息):
    '把消息的 inserted_at 读成纪元毫秒'
    时刻=解析导出时间(消息.插入于)
    if 时刻 is None:
        raise 导出对话错误('消息 '+str(消息.标识)+' 的 inserted_at 无效')
    return 时刻

def 转换对话(文件,选项):
    '把一段对话换成会话种子。内容过滤撤回的问答整段不写入'
    链=选择分支(文件)
    日志=日志建造(选项)
    原文='' if 文件.标题 is None else 文件.标题
    归一=归一化会话标题(原文,选项.最大标题字节)
    标题=None if len(归一)==0 else 归一
    轮次=0
    撤回=0
    下标=0
    while 下标<len(链):
        用户=链[下标]
        if 用户.角色!='USER':
            下标=下标+1
            continue
        回复=None
        if 下标+1<len(链) and 链[下标+1].角色=='ASSISTANT':
            回复=链[下标+1]
            下标=下标+1
        if 回复 is not None and 回复.状态=='CONTENT_FILTER':
            撤回=撤回+1
            下标=下标+1
            continue
        轮次=轮次+1
        日志.一轮(轮次,用户,回复)
        if 轮次==1 and 标题 is not None:
            日志.添加({
                'type':'session/title',
                'data':{'title':标题,'messageSeqs':[],'source':{'kind':'user'}},
            })
        下标=下标+1
    #一轮都没有：没人说话，或每一问都被内容过滤撤回
    if 轮次==0:
        if 撤回==0:
            raise 导出对话错误('对话里没有用户消息')
        raise 导出对话错误('这段对话的每个问题都被内容过滤撤回了')
    return 转换结果(标题,日志.事件[0]['time'],日志.事件)

def 片段们(消息):
    '映射这条消息里认识的片段。认识的类型缺字段就拒绝整段对话'
    结果=[]
    下标=0
    for 信封 in 消息.片段:
        try:
            片段=解析已知片段(信封)
        except 导出对话错误 as 错误:
            raise 导出对话错误(
                '消息 '+str(消息.标识)+' 的片段 '+str(下标)+'（'+信封['type']+'）格式不对：'+str(错误),
            ) from 错误
        if 片段 is not None:
            结果.append(片段)
        下标=下标+1
    return 结果

def 排除的回复(回复,模板,步数):
    '不能进模型历史的回复换成固定错误码。不认识的状态只写进说明'
    if 模板 is not None:
        return {'code':'DEEPSEEK_EXPORT_TEMPLATE_RESPONSE','message':模板}
    if 回复.状态!='FINISHED':
        码=未完成状态码[回复.状态] if 回复.状态 in 未完成状态码 else 'DEEPSEEK_EXPORT_UNFINISHED_REPLY'
        return {
            'code':码,
            'message':'原始回复以状态 '+json.dumps(回复.状态,ensure_ascii=False)+' 结束，已从模型上下文中排除。',
        }
    if 步数==0:
        return {'code':'DEEPSEEK_EXPORT_EMPTY_REPLY','message':'原始回复没有可导入的内容。'}
    return None

def 助手消息(标识,内容):
    '导入的助手消息都记成同一种模型来源'
    来源={'kind':'model'}
    来源.update(导入模型来源)
    return {'id':标识,'role':'assistant','content':内容,'source':来源}
