'查看者分叉：能不能切、孩子准备、重放，以及列表和投影上的分支事实'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import sys
lazy from .....基础设施.通用工具 import 当前毫秒
lazy from dataclasses import dataclass as 数据类
lazy from ....liveshare协议 import 身份工具
lazy from ...分叉谱系 import 分叉谱系键,构造分叉谱系值
lazy from ...查看者通道 import 获取查看者请求目标
lazy from ..分叉.分叉策略 import 决定分叉,分叉决定,分叉请求
lazy from ..分叉.分叉注册表 import 分叉孩子,分叉操作
lazy from ..线路json import 线路json工具
lazy from .查看者派发 import 请求的会话标识,请求的边界,请求的操作标识,请求的关联标识

__all__=['创建查看者分叉']

@数据类(frozen=True)
class 在途分叉:
    '同一个操作标识上还没写完的分叉'
    边界序号:object
    回答:object=None

@数据类(frozen=True)
class 查看者分叉面:
    '分叉编排交回的操作'
    回答分叉:object
    准备冷孩子:object
    标注会话列表:object
    谱系于:object
    带谱系回答:object
    带谱系帧:object

def 说明错误(错误:object)->str:
    return str(错误)

def 留痕(依赖:object,消息:str):
    '查看者管线里的诊断。宿主上下文在依赖里，没有就只能写标准错误'
    上下文=依赖.get('ctx') if isinstance(依赖,dict) else None
    if 上下文 is not None:
        上下文.日志.警告(消息)
        return
    sys.stderr.write(消息+'\n')

def 创建查看者分叉(输入:dict)->查看者分叉面:
    '分叉编排。分派和分叉互相调用，只在回答请求时才问对方'
    依赖=输入['deps']
    寿命=输入['lifecycle']
    分派=输入['dispatch']
    在途={}

    def 准备冷孩子(孩子会话标识:str,查看者:dict,先前:object)->object:
        '先把冷孩子激活，再按注册表重判。激活失败单独报'
        准备=依赖.get('prepareChild')
        try:
            if 准备 is not None:
                准备(孩子会话标识)
        except Exception as 错误:
            return 分叉决定(False,'fork-prepare-failed','准备这个分叉失败：'+说明错误(错误))
        分叉=依赖.get('forks')
        if 分叉 is None:
            return 先前
        return 分叉.允许提示(孩子会话标识,查看者)

    def 分叉请求键(分享标识:str,行动者:dict,源会话:str,边界:object)->str:
        return '\0'.join([
            分享标识,行动者['providerId'],行动者['tenantId'],行动者['subjectId'],源会话,
            'end' if 边界 is None else str(边界),
        ])

    def 处理子代信封(信封:object)->bool:
        孩子=None if 获取查看者请求目标(信封) is None else 获取查看者请求目标(信封).get('childSessionId')
        return isinstance(孩子,str) and 孩子!=''

    def 对齐回答(已记录:object,关联:object)->object:
        if 关联 is None or not 线路json工具.是记录(已记录) or 'rpcId' not in 已记录:
            return 已记录
        副本=dict(已记录)
        副本['rpcId']=关联
        return 副本

    def 操作身份(分享标识:str,行动者:dict,源会话:str,操作标识:str|None)->str|None:
        if 操作标识 is None:
            return None
        return '\0'.join([
            行动者['providerId'],行动者['tenantId'],行动者['subjectId'],分享标识,源会话,操作标识,
        ])

    def 操作冲突()->dict:
        return {'status':409,'body':{'error':'fork-operation-conflict','message':'这个请求已经在另一个边界创建了分叉'}}

    def 执行失败(孩子会话标识:str)->dict:
        return {
            'status':503,
            'body':{
                'error':'fork-enforcement-failed',
                'message':'分叉 '+孩子会话标识+' 在创建时没有只读限制，不能被驱动',
                'sessionId':孩子会话标识,
            },
        }

    def 切出的会话(回答:dict)->str|None:
        if 回答['status']!=200 or not 线路json工具.是记录(回答.get('body')):
            return None
        结果=回答['body'].get('result')
        if not 线路json工具.是记录(结果) or 结果.get('ok') is not True or not 线路json工具.是记录(结果.get('value')):
            return None
        会话=结果['value'].get('sessionId')
        if isinstance(会话,str) and 会话!='':
            return 会话
        return None

    def 回答分叉(分享标识:str,路径:str,正文:object,行动者:dict)->dict:
        '先判能不能切，再交给所有者自己的分叉。同一操作标识重放同一个孩子'
        #没有分享、被拒或没写源会话就停
        读取状态=依赖.get('forkStateOf')
        分享=None if 读取状态 is None else 读取状态(分享标识)
        if 分享 is None:
            return {'status':404,'body':{'error':'share-not-found'}}
        拒绝=寿命.分享拒绝(分享标识,行动者)
        if 拒绝 is not None:
            return 拒绝
        源会话=请求的会话标识(正文)
        if 源会话 is None:
            return {'status':400,'body':{'error':'fork-session-required','message':'分叉请求必须写明它从哪个会话分出'}}
        边界=请求的边界(正文)
        请求=分叉请求(分享标识,源会话,分叉请求键(分享标识,行动者,源会话,边界),边界)
        决定=决定分叉(分享,请求,当前毫秒())

        #决定不通过就 403
        if not 决定.允许:
            留痕(依赖,'[liveshare] 分叉被拒绝 share='+分享标识+' code='+决定.拒绝码+' source='+源会话+' viewer='+行动者['subjectId'])
            return {'status':403,'body':{'error':决定.拒绝码,'message':决定.说明}}

        #在途或已记录的操作按边界重放
        身份=操作身份(分享标识,行动者,源会话,请求的操作标识(正文))
        if 身份 is None and 处理子代信封(正文):
            return {'status':403,'body':{'error':'fork-identity-required','message':'为分叉子会话命名需要 rpcId 或 operationId'}}
        if 身份 is not None:
            待定=在途.get(身份)
            if 待定 is not None:
                if 待定.边界序号!=决定.边界序号:
                    return 操作冲突()
                return {'status':待定.回答['status'],'body':对齐回答(待定.回答['body'],请求的关联标识(正文))}
            分叉=依赖.get('forks')
            既有操作=None if 分叉 is None else 分叉.查找操作(身份)
            if 既有操作 is not None:
                if 既有操作.boundary!=决定.边界序号:
                    return 操作冲突()
                if 既有操作.childSessionId!='':
                    if 既有操作.ready:
                        return {'status':既有操作.status,'body':对齐回答(既有操作.body,请求的关联标识(正文))}
                    return 执行失败(既有操作.childSessionId)

        def 创建():
            #先占住操作再调用所有者的分叉
            分叉表=依赖.get('forks')
            if 身份 is not None and 分叉表 is not None:
                分叉表.预留操作(身份,决定.边界序号)
            回答=分派().分派调用(路径,正文,分享标识,行动者)
            孩子=切出的会话(回答)
            if 孩子 is None:
                return 回答

            #记下孩子并通知访问变了
            if 分叉表 is not None:
                分叉表.记录孩子(分叉孩子(
                    孩子,分享标识,源会话,决定.边界序号,
                    {'providerId':行动者['providerId'],'tenantId':行动者['tenantId'],'subjectId':行动者['subjectId']},
                    time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),
                ))
            变了=依赖.get('accessChanged')
            if 变了 is not None:
                变了()

            #装上只读限制。没装上就 503
            装上=None
            执行=依赖.get('enforceChild')
            try:
                if 执行 is not None:
                    装上=执行(孩子,{'write':分享.sessionMode=='write'})
            except Exception as 错误:
                留痕(依赖,'[liveshare] 分叉执行安装失败 share='+分享标识+' child='+孩子+' viewer='+行动者['subjectId']+' error='+说明错误(错误))
            if 装上 is not None:
                寿命.持有执行(孩子,装上)
            就绪=装上 is not None
            if 身份 is not None and 分叉表 is not None:
                分叉表.记录操作(分叉操作(
                    身份,孩子,决定.边界序号,就绪,
                    回答['status'] if 就绪 else 503,
                    回答['body'] if 就绪 else 执行失败(孩子)['body'],
                ))

            #没装上就告诉调用方不能驱动
            if not 就绪:
                return 执行失败(孩子)
            留痕(依赖,'[liveshare] 已创建分叉 share='+分享标识+' child='+孩子+' boundary='+str(决定.边界序号)+' viewer='+行动者['subjectId'])
            return 回答

        #没有操作标识就直接创建，有则挡住并发
        if 身份 is None:
            return 创建()
        在途[身份]=在途分叉(决定.边界序号)
        try:
            结果=创建()
            object.__setattr__(在途[身份],'回答',结果)#冻结记录仍要原地写，并发读取认的是这一条
            return 结果
        finally:
            在途.pop(身份,None)

    def 谱系于表(分享标识:str,会话标识:str,行动者:dict,分叉:object)->dict|None:
        if 分叉 is None:
            return None
        孩子=分叉.查找孩子(会话标识)
        if 孩子 is None or 孩子.shareId!=分享标识:
            return None
        if 身份工具.身份键(孩子.creator)!=身份工具.身份键(行动者):
            return None
        return 构造分叉谱系值(孩子.sourceSessionId)

    def 带值(投影块:object,谱系:dict)->dict:
        记录=投影块 if 线路json工具.是记录(投影块) else {}
        投影值=记录['values'] if 线路json工具.是记录(记录.get('values')) else {}
        序号=记录['asOfSeq'] if isinstance(记录.get('asOfSeq'),(int,float)) and not isinstance(记录.get('asOfSeq'),bool) else 0
        副本=dict(记录)
        副本['asOfSeq']=序号
        值副本=dict(投影值)
        值副本[分叉谱系键]=谱系
        副本['values']=值副本
        return 副本

    def 列表提示(投影块:object,谱系:dict)->dict:
        记录=投影块 if 线路json工具.是记录(投影块) else {}
        副本=带值(记录,谱系)
        副本['kind']='sequenced' if 记录.get('kind')=='sequenced' else 'cached'
        return 副本

    def 标注会话列表(回答:dict,分享标识:str,行动者:dict)->dict:
        if 回答['status']!=200 or not 线路json工具.是记录(回答.get('body')):
            return 回答
        结果=回答['body'].get('result')
        if not 线路json工具.是记录(结果) or 结果.get('ok') is not True or not 线路json工具.是记录(结果.get('value')):
            return 回答
        项列=结果['value'].get('items')
        if not isinstance(项列,list):
            return 回答
        分叉=依赖.get('forks')
        新项=[]
        for 会话项 in 项列:
            if not 线路json工具.是记录(会话项) or not isinstance(会话项.get('sessionId'),str):
                新项.append(会话项)
                continue
            谱系=谱系于表(分享标识,会话项['sessionId'],行动者,分叉)
            if 谱系 is None:
                新项.append(会话项)
            else:
                副本=dict(会话项)
                副本['projections']=列表提示(会话项.get('projections'),谱系)
                新项.append(副本)
        体=dict(回答['body'])
        新结果=dict(结果)
        新值=dict(结果['value'])
        新值['items']=新项
        新结果['value']=新值
        体['result']=新结果
        return {'status':回答['status'],'body':体}

    def 带谱系回答(回答:dict,谱系:dict)->dict:
        if 回答['status']!=200 or not 线路json工具.是记录(回答.get('body')):
            return 回答
        结果=回答['body'].get('result')
        if not 线路json工具.是记录(结果) or 结果.get('ok') is not True or not 线路json工具.是记录(结果.get('value')):
            return 回答
        体=dict(回答['body'])
        新结果=dict(结果)
        新值=dict(结果['value'])
        新值['projections']=带值(结果['value'].get('projections'),谱系)
        新结果['value']=新值
        体['result']=新结果
        新回答=dict(回答)
        新回答['body']=体
        return 新回答

    def 带谱系帧(帧列:list,端点:str,请求会话:str|None,谱系于:可调用)->list:
        '同步帧。投影块补上这个读者自己的分支事实'
        结果=[]
        for 帧 in 帧列:
            if not 线路json工具.是记录(帧):
                结果.append(帧)
                continue
            if 端点=='session/follow':
                #follow 只给带谱系的快照补投影
                谱系=None if 请求会话 is None else 谱系于(请求会话)
                if 帧.get('type')=='snapshot' and 谱系 is not None:
                    副本=dict(帧)
                    副本['projections']=带值(帧.get('projections'),谱系)
                    结果.append(副本)
                else:
                    结果.append(帧)
                continue

            #control 的 baseline 按会话补谱系
            帧值=帧.get('value') if 线路json工具.是记录(帧.get('value')) else None
            投影=帧值.get('projections') if 帧值 is not None and 线路json工具.是记录(帧值.get('projections')) else None
            if 帧.get('type')!='baseline' or 帧值 is None or 投影 is None:
                结果.append(帧)
                continue
            标注={}
            for 会话标识,投影块 in 投影.items():
                谱系=谱系于(会话标识)
                标注[会话标识]=投影块 if 谱系 is None else 带值(投影块,谱系)
            新值=dict(帧值)
            新值['projections']=标注
            副本=dict(帧)
            副本['value']=新值
            结果.append(副本)
        return 结果

    def 取谱系于(分享标识:str,会话标识:str,行动者:dict)->dict|None:
        '用这份依赖里的分叉表取谱系'
        return 谱系于表(分享标识,会话标识,行动者,依赖.get('forks'))
    return 查看者分叉面(回答分叉,准备冷孩子,标注会话列表,取谱系于,带谱系回答,带谱系帧)
