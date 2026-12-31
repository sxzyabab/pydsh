'把一段导出的 DeepSeek 对话树变成一份会话的种子日志'
from __future__ import annotations
lazy import json
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from ...会话.会话标题 import 标题文本工具
lazy from .格式 import (
    导出格式工具,请求片段,回复片段,模板片段,思考片段,
    搜索片段,打开片段,链接片段,文件片段,
)
lazy from .工具片段 import 工具片段工具
lazy from .图像 import 已存图片表
lazy from .异常 import 导出对话错误
if 仅类型检查:
    from .格式 import 导出消息,对话文件
    from .工具片段 import 待写入调用
__all__=[
    '图片引用','分支消息','对话分支','转换结果','转换选项',
    '对话工具',
]

导入模型来源={'provider':'deepseek-chat-export','model':'deepseek-chat-export'}
未完成状态码={
    'FAILED':'DEEPSEEK_EXPORT_FAILED',
    'TIMEOUT':'DEEPSEEK_EXPORT_TIMEOUT',
    'CONTEXT_LENGTH_EXCEEDED':'DEEPSEEK_EXPORT_CONTEXT_LENGTH_EXCEEDED',
    'INCOMPLETE':'DEEPSEEK_EXPORT_INCOMPLETE',
    'WIP':'DEEPSEEK_EXPORT_WIP',
}


@数据类(frozen=True)
class 图片引用:
    '对话里一条带导出路径的图片。导出路径定位压缩包条目，文件标识写进图片附件块'
    导出路径:str
    文件标识:str


@数据类(frozen=True)
class 分支消息:
    '选中分支上的一条消息，连同解析好的已知片段'
    标识:int
    角色:str
    状态:str
    插入时间文本:str
    片段:tuple

    @classmethod
    def 从导出消息(类,消息:导出消息)->分支消息:
        '解析一条消息的已知片段；不认识的片段类型跳过，已知类型字段不对时整条消息失败'
        片段列表=[]
        for 下标,信封 in enumerate(消息.片段信封):
            类型='' if 'type' not in 信封 else str(信封['type'])
            try:
                片段=导出格式工具.解析已知片段(信封)
            except 导出对话错误 as 错误:
                raise 导出对话错误(
                    f'消息 {消息.标识} 的片段 {下标}（{类型}）格式不对：{错误}',
                ) from 错误
            if 片段 is not None:
                片段列表.append(片段)
        return 类(
            消息.标识,
            消息.角色,
            消息.状态,
            消息.插入时间文本,
            tuple(片段列表),
        )


@数据类(frozen=True)
class 对话分支:
    '从根到选中消息的一条分支，片段已经解析'
    标题:str|None
    消息列表:tuple

    def 图片引用(自身)->tuple:
        '选中的分支里，图片的导出路径到文件标识。只认用户消息，助手不会附图'
        引用列表=[]
        for 消息 in 自身.消息列表:
            if 消息.角色!='USER':
                continue
            for 片段 in 消息.片段:
                if not isinstance(片段,文件片段):
                    continue
                for 文件 in 片段.文件:
                    if 文件.是图片 is not True or 文件.导出路径 is None:
                        continue
                    引用列表.append(图片引用(文件.导出路径,文件.标识))
        return tuple(引用列表)


@数据类(frozen=True)
class 转换结果:
    '一段已经换成种子日志的对话。标题归一后为空就是没有标题，事件从 seq 0 连续'
    标题:str|None
    创建于:int
    事件列表:tuple


@数据类
class 转换选项:
    '让转换可重复的输入。图片按导出文件标识索引，没有就全部变成合成文件卡片'
    生成新标识:object
    最大标题字节:int
    图片:已存图片表|None=None


class 回复步骤:
    '回复里的一步。阶段号只在这一步里出现过工具片段时才有'
    def __init__(自身):
        '空步，等片段往里填'
        自身.内容块列表=[]
        自身.调用列表=[]
        自身.耗时毫秒=0
        自身.阶段标识=None


class 日志建造:
    '按连续 seq 和不倒退的时间攒种子事件。选项提供标识和已保存的图片引用'
    def __init__(自身,选项:转换选项):
        '记下转换选项，从空事件表与零时刻开始'
        自身.选项=选项
        自身.事件列表=[]
        自身.时刻=0

    def 追加事件(自身,事件:dict)->int:
        '补上 seq 和时间，返回这条的 seq'
        序号=len(自身.事件列表)
        完整=dict(事件)
        完整['seq']=序号
        完整['time']=自身.时刻
        自身.事件列表.append(完整)
        return 序号

    def 生成新标识(自身)->str:
        '向调用方要一个新标识'
        return 自身.选项.生成新标识()

    @staticmethod
    def 读取消息时间(消息:分支消息)->int:
        '把消息的 inserted_at 读成纪元毫秒'
        时刻=导出格式工具.解析导出时间(消息.插入时间文本)
        if 时刻 is None:
            raise 导出对话错误(f'消息 {消息.标识} 的 inserted_at 无效')
        return 时刻

    @staticmethod
    def 拼接链接行(结果:tuple)->str|None:
        'READ_LINK 记成 Markdown 链接。什么都没写的结果丢掉'
        行列表=[]
        for 链接项 in 结果:
            网址=工具片段工具.读取非空文本(链接项.网址)
            标题=工具片段工具.读取非空文本(链接项.标题)
            if 网址 is not None:
                文字=网址 if 标题 is None else 标题
                行列表.append(f'[{文字}]({网址})')
            elif 标题 is not None:
                行列表.append(标题)
        if len(行列表)==0:
            return None
        return '\n'.join(行列表)

    @staticmethod
    def 生成排除原因(回复:分支消息,模板:str|None,步数:int)->dict|None:
        '不能进模型历史的回复换成固定错误码。不认识的状态只写进说明'
        if 模板 is not None:
            return {'code':'DEEPSEEK_EXPORT_TEMPLATE_RESPONSE','message':模板}
        if 回复.状态!='FINISHED':
            错误码=未完成状态码[回复.状态] if 回复.状态 in 未完成状态码 else 'DEEPSEEK_EXPORT_UNFINISHED_REPLY'
            状态文本=json.dumps(回复.状态,ensure_ascii=False)
            return {
                'code':错误码,
                'message':f'原始回复以状态 {状态文本} 结束，已从模型上下文中排除。',
            }
        if 步数==0:
            return {'code':'DEEPSEEK_EXPORT_EMPTY_REPLY','message':'原始回复没有可导入的内容。'}
        return None

    @staticmethod
    def 构造助手消息(标识:str,内容:list)->dict:
        '导入的助手消息都记成同一种模型来源'
        来源={'kind':'model'}
        来源.update(导入模型来源)
        return {'id':标识,'role':'assistant','content':内容,'source':来源}

    def 追加一轮(自身,轮次:int,用户:分支消息,回复:分支消息|None):
        '写入一轮。没有回复、被模板替换或没有可导入内容时，这一轮以错误结束'
        自身.时刻=max(自身.时刻,日志建造.读取消息时间(用户))
        自身.追加事件({'type':'turn/start','data':{'turn':轮次}})
        步骤号=1
        自身.追加事件({'type':'step/start','data':{'turn':轮次,'step':步骤号}})
        #第一轮插一个空的系统头：占住表面节点 0，恢复时智能体替换它，而不是在导入历史后面再追加一条系统消息
        if 轮次==1:
            系统头={
                'id':自身.生成新标识(),
                'role':'system',
                'content':[],
                'source':{'kind':'system-prompt'},
            }
            自身.追加事件({
                'type':'system/message',
                'data':{'turn':轮次,'step':步骤号,'message':系统头},
                'surfaceOp':'append',
            })
        自身.追加事件({
            'type':'user/message',
            'data':自身.构造用户消息(用户),
            'surfaceOp':'append',
        })
        #导出里没有回复：这一轮以固定错误码结束，仍留在模型历史里
        if 回复 is None:
            自身.结束一轮(轮次,步骤号,{
                'kind':'error',
                'error':{
                    'code':'DEEPSEEK_EXPORT_NO_REPLY',
                    'message':'导出里没有这条消息的回复。',
                },
            })
            return
        自身.时刻=max(自身.时刻,日志建造.读取消息时间(回复))
        步骤,模板=自身.拆分回复步骤(回复)
        排除=日志建造.生成排除原因(回复,模板,len(步骤))
        if 排除 is not None:
            自身.结束一轮(轮次,步骤号,{'kind':'error','error':排除})
            return
        #每一步一条助手消息，随后是本步的工具调用与结果；最后一步不关步，交给 结束一轮
        for 位置,一步 in enumerate(步骤):
            if 位置>0:
                步骤号=步骤号+1
                自身.追加事件({'type':'step/start','data':{'turn':轮次,'step':步骤号}})
            自身.时刻=自身.时刻+一步.耗时毫秒
            内容列表=list(一步.内容块列表)
            for 调用 in 一步.调用列表:
                内容列表.append(调用.调用块)
            自身.追加事件({
                'type':'assistant/message',
                'data':{
                    'turn':轮次,
                    'step':步骤号,
                    'message':日志建造.构造助手消息(自身.生成新标识(),内容列表),
                    'stream':[],
                },
                'surfaceOp':'append',
            })
            调用序号列表=[]
            for 调用 in 一步.调用列表:
                调用序号列表.append(自身.追加事件({
                    'type':'tool/call',
                    'data':{
                        'turn':轮次,
                        'step':步骤号,
                        'callId':调用.调用块['id'],
                        'name':调用.调用块['name'],
                        'arguments':调用.调用块['arguments'],
                    },
                }))
            for 下标,调用 in enumerate(一步.调用列表):
                数据={
                    'turn':轮次,
                    'step':步骤号,
                    'message':工具片段工具.构造工具结果(自身.生成新标识(),调用),
                }
                if 调用.呈现元 is not None:
                    数据['meta']=调用.呈现元
                自身.追加事件({
                    'type':'tool/result',
                    'data':数据,
                    'surfaceOp':'append',
                    'sourceEventSeqs':[调用序号列表[下标]],
                })
            if 位置<len(步骤)-1:
                自身.追加事件({'type':'step/end','data':{'turn':轮次,'step':步骤号}})
        自身.结束一轮(轮次,步骤号,{'kind':'completed'})

    def 结束一轮(自身,轮次:int,步骤号:int,原因:dict):
        '关上当前步和这一轮'
        自身.追加事件({'type':'step/end','data':{'turn':轮次,'step':步骤号}})
        自身.追加事件({'type':'turn/end','data':{'turn':轮次,'reason':原因}})

    def 构造用户消息(自身,消息:分支消息)->dict:
        '用户文本和文件。没有任何内容时留一块空文本，行还能画出来'
        附件=[]
        文本行列表=[]
        #正文与附件分开收：图片有存档引用就用图片块，没有就退成合成文件卡
        for 片段 in 消息.片段:
            if isinstance(片段,请求片段):
                文本行列表.append(片段.内容)
            elif isinstance(片段,文件片段):
                for 文件 in 片段.文件:
                    图片=None
                    if 文件.是图片 and 自身.选项.图片 is not None:
                        图片=自身.选项.图片.附件块(文件.标识)
                    if 图片 is None:
                        附件.append({
                            'type':'file',
                            'attachment':工具片段工具.构造合成文件引用(文件),
                        })
                    else:
                        附件.append(图片)
            elif isinstance(片段,(回复片段,模板片段,思考片段,搜索片段,打开片段,链接片段)):
                continue
            else:
                raise 导出对话错误(f'用户消息里有不认识的片段：{type(片段).__name__}')
        文本='\n'.join(文本行列表)
        if len(文本.strip())>0:
            内容=附件+[{'type':'text','text':文本}]
        elif len(附件)>0:
            内容=附件
        else:
            内容=[{'type':'text','text':''}]
        return {
            'id':自身.生成新标识(),
            'role':'user',
            'content':内容,
            'source':{'kind':'user'},
        }

    def 拆分回复步骤(自身,回复:分支消息)->tuple:
        '按阶段和工具调用把回复拆成多步，并记下第一条服务端模板'
        步骤=[]
        模板=None
        当前=回复步骤()

        def 推进一步():
            '当前步里有字或有调用才收下'
            nonlocal 当前
            if len(当前.内容块列表)==0 and len(当前.调用列表)==0:
                return
            步骤.append(当前)
            当前=回复步骤()

        def 追加内容(内容块:dict):
            '工具调用之后的文本另起一步'
            if len(当前.调用列表)>0:
                推进一步()
            当前.内容块列表.append(内容块)

        def 追加调用(调用:待写入调用,阶段标识:int|None):
            '阶段变了就另起一步。只有调用带阶段'
            nonlocal 当前
            if 阶段标识 is not None:
                if 当前.阶段标识 is not None and 阶段标识!=当前.阶段标识:
                    推进一步()
                当前.阶段标识=阶段标识
            当前.调用列表.append(调用)

        #思考和回答进内容，搜索和打开进调用，模板只留第一份
        for 片段 in 回复.片段:
            if isinstance(片段,思考片段):
                if len(片段.内容)>0:
                    追加内容({'type':'reasoning','text':片段.内容})
                #思考耗时记在这一步上，整步写完时一次加进时间轴
                耗时秒=0 if 片段.耗时秒 is None else 片段.耗时秒
                当前.耗时毫秒=当前.耗时毫秒+int(耗时秒*1000+0.5)
            elif isinstance(片段,回复片段):
                if len(片段.内容)>0:
                    追加内容({'type':'text','text':片段.内容})
            elif isinstance(片段,搜索片段):
                #未完成的搜索是不完整的记录，回放成空
                if 片段.状态=='WIP':
                    continue
                调用=工具片段工具.构造搜索调用(自身.生成新标识(),片段)
                if 调用 is not None:
                    追加调用(调用,片段.阶段标识)
            elif isinstance(片段,打开片段):
                网址=工具片段工具.读取非空文本(片段.网址)
                #没有地址的记录是导出写在真正打开旁边的阶段标记，不回放
                if 片段.状态=='WIP' or 网址 is None:
                    continue
                追加调用(
                    工具片段工具.构造打开调用(自身.生成新标识(),片段,网址),
                    片段.阶段标识,
                )
            elif isinstance(片段,链接片段):
                文本=日志建造.拼接链接行(片段.结果)
                if 文本 is not None:
                    追加内容({'type':'text','text':文本})
            elif isinstance(片段,模板片段):
                if 模板 is None:
                    模板=片段.内容
            elif isinstance(片段,(请求片段,文件片段)):
                continue
            else:
                raise 导出对话错误(f'助手回复里有不认识的片段：{type(片段).__name__}')
        推进一步()
        return 步骤,模板


class 对话工具:
    '从导出对话树选出分支，并换成会话种子'

    @staticmethod
    def 选择分支(文件:对话文件)->对话分支:
        '从根走到 current_message_id。这个字段空着或对不上时走到标识最大的那条；片段在这里解析一次'
        按消息标识={}
        最新=None
        for 消息 in 文件.消息:
            if 消息.标识 in 按消息标识:
                raise 导出对话错误(f'消息标识 {消息.标识} 重复')
            按消息标识[消息.标识]=消息
            if 最新 is None or 消息.标识>最新.标识:
                最新=消息
        if 最新 is None:
            raise 导出对话错误('对话里没有消息')
        选中=None
        if 文件.当前消息标识 is not None and 文件.当前消息标识 in 按消息标识:
            选中=按消息标识[文件.当前消息标识]
        消息链=[]
        消息=选中 if 选中 is not None else 最新
        while True:
            if len(消息链)==len(按消息标识):
                raise 导出对话错误(f'消息 {消息.标识} 处在父节点环里')
            消息链.append(消息)
            if 消息.父标识 is None:
                消息链.reverse()
                return 对话分支(
                    文件.标题,
                    tuple(分支消息.从导出消息(分支项) for 分支项 in 消息链),
                )
            if 消息.父标识 not in 按消息标识:
                raise 导出对话错误(f'消息的父节点 {消息.父标识} 不存在')
            消息=按消息标识[消息.父标识]

    @staticmethod
    def 转换对话(分支:对话分支,选项:转换选项)->转换结果:
        '把一条已选中的对话分支换成会话种子。内容过滤撤回的问答整段不写入'
        消息链=分支.消息列表
        日志=日志建造(选项)
        原文='' if 分支.标题 is None else 分支.标题
        归一=标题文本工具.归一化会话标题(原文,选项.最大标题字节)
        标题=None if len(归一)==0 else 归一
        轮次=0
        撤回=0
        下标=0
        #沿链走一问一答。只有紧跟在 USER 后面的 ASSISTANT 才算这一问的回复
        while 下标<len(消息链):
            用户=消息链[下标]
            if 用户.角色!='USER':
                下标=下标+1
                continue
            回复=None
            if 下标+1<len(消息链) and 消息链[下标+1].角色=='ASSISTANT':
                回复=消息链[下标+1]
                下标=下标+1
            if 回复 is not None and 回复.状态=='CONTENT_FILTER':
                撤回=撤回+1
                下标=下标+1
                continue
            轮次=轮次+1
            日志.追加一轮(轮次,用户,回复)
            #标题跟第一轮一起写，写在第一轮的事件之后
            if 轮次==1 and 标题 is not None:
                日志.追加事件({
                    'type':'session/title',
                    'data':{'title':标题,'messageSeqs':[],'source':{'kind':'user'}},
                })
            下标=下标+1
        #一轮都没有：没人说话，或每一问都被内容过滤撤回
        if 轮次==0:
            if 撤回==0:
                raise 导出对话错误('对话里没有用户消息')
            raise 导出对话错误('这段对话的每个问题都被内容过滤撤回了')
        return 转换结果(标题,日志.事件列表[0]['time'],tuple(日志.事件列表))
