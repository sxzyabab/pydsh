'冷安全会话列表与搜索投影'
import time
from ..智能体与模型.类型列表 import 会话搜索结果上限,会话搜索片段最大码点
from ..请求面.远程错误与并发 import 远程错误消息
from ....会话检索.会话查询 import 会话查询上限非法,会话查询游标过期
from ..异常 import 远程错误

__all__=['应用会话列表元数据','截断码位','会话列表']

搜索提供方调用上限=100
会话搜索查询最大字节=500
消息类型=set(['user/message','assistant/message'])

def 应用会话列表元数据(状态,事件):
    '按事件推进 sessionListMetadata。turn/start 之后不再空白。状态与事件为 dict'
    空白=状态['blank'] and 事件['type']!='turn/start'
    最近提示=状态['lastPromptAt'] if 'lastPromptAt' in 状态 else None
    源=事件['data']['source'] if 'data' in 事件 and isinstance(事件['data'],dict) and 'source' in 事件['data'] else None
    种类=源['kind'] if isinstance(源,dict) and 'kind' in 源 else None
    if 事件['type']=='user/message' and 种类=='user':
        最近提示=事件['time']
    if 空白==状态['blank'] and 最近提示==(状态['lastPromptAt'] if 'lastPromptAt' in 状态 else None):
        return 状态
    return {'blank':空白,'lastPromptAt':最近提示}

def 初值列表元数据():
    'sessionListMetadata 初值'
    return {'blank':True,'lastPromptAt':None}

def 不变折叠(状态,_事件):
    'imageLimits 状态不变'
    return 状态

def 按更新时间(项):
    '列表排序键。项为 dict'
    return 项['updatedAt']

def 截断码位(值,上限):
    '最长前缀，至多上限个 Unicode 码位'
    计数=0
    for 下标,字 in enumerate(值):
        if 计数==上限:
            return 值[:下标]
        计数+=1
    return 值

class 会话列表:
    '拥有列表投影注册、冷摘要与授权搜索'

    def __init__(自身,上下文,工作切片毫秒=16):
        '注册 sessionListMetadata 列'
        自身._上下文=上下文
        自身._工作切片毫秒=工作切片毫秒
        上下文.sessionProjections.登记({
            'key':'sessionListMetadata',
            'init':初值列表元数据,
            'apply':应用会话列表元数据,
            #'wire':{'view':直通视图},
            'stateVersion':1,
        })
        def 挂附件(附件上下文):
            '注册 imageLimits 列'
            def 视图图像上限(_状态):
                '读附件上限'
                return 附件上下文.attachments.imageLimits
            def 初值图像上限():
                '无状态'
                return None
            上下文.sessionProjections.登记({
                'key':'imageLimits',
                'init':初值图像上限,
                'apply':不变折叠,
                'wire':{'view':视图图像上限},
                'stateVersion':1,
            })
        上下文.依赖启动(['attachments'],挂附件)

    def 构建会话摘要(自身,会话):
        '构建当前附着会话摘要。智能体必须就是这份会话才算可用'
        投影=自身._投影(会话.header,会话)
        元数据=投影['values']['sessionListMetadata'] if 投影 is not None and 'values' in 投影 and 'sessionListMetadata' in 投影['values'] else None
        智能体=自身._上下文.agents.获取(会话.id)
        条目={
            'sessionId':会话.id,
            'updatedAt':自身._更新时间(会话.header,元数据),
            'agentAvailable':智能体 is not None and getattr(智能体,'session',None) is 会话,
            'formatStatus':'current',
            'running':智能体.status=='running' if 智能体 is not None else False,
            'blank':元数据['blank'] if 元数据 is not None else 会话.seq==0,
        }
        条目.update(自身._列表字段(会话.header))
        if 投影 is not None:
            条目['projections']=投影
        return 条目

    def 读取会话列表(自身,信号=None):
        '读可见附着与持久会话摘要。每到工作切片就让出一次线程'
        记录列表=自身._上下文.sessionQuery.listSessions(None)
        条目=[]
        冷记录=[]
        让出期限=time.perf_counter()+自身._工作切片毫秒/1000.0
        for 记录 in 记录列表:
            头=记录['header']
            活=自身._上下文.sessions.get(头['id'])
            if 活 is not None:
                条目.append(自身.构建会话摘要(活))
            elif 'cwd' in 头 and 头['cwd'] is not None:
                冷记录.append(记录)
            if time.perf_counter()>=让出期限:
                time.sleep(0)
                让出期限=time.perf_counter()+自身._工作切片毫秒/1000.0
        for 记录 in 冷记录:
            条目.append(自身._冷摘要(记录))
            if time.perf_counter()>=让出期限:
                time.sleep(0)
                让出期限=time.perf_counter()+自身._工作切片毫秒/1000.0
        条目.sort(key=按更新时间,reverse=True)
        return 条目

    def 搜索消息(自身,查询,信号):
        '搜索可见消息内容'
        规范化=自身._规范化查询(查询)
        提供方=自身._上下文.获取服务('sessionQuery')
        if 提供方 is None:
            raise 远程错误('gateway/internal','会话搜索不可用：此部署没有挂载 @deepseek-ai/dsh-session-query',{})
        try:
            #先收有工作目录的可见会话，一个都没有就空结果
            可见=提供方.listSessions(None)
            可见标识=set()
            for 记录 in 可见:
                头=记录['header']
                if 'cwd' in 头 and 头['cwd'] is not None:
                    可见标识.add(头['id'])
            if len(可见标识)==0:
                return {'items':[],'hasMore':False}
            授权=[]
            接受过的标识=set()
            见过游标=set()
            游标=None
            调用次数=0
            页上限=会话搜索结果上限

            #按页收集，直到超过上限或没有下一页；坏页缩小或整段重来
            while len(授权)<=会话搜索结果上限:
                if 调用次数>=搜索提供方调用上限:
                    raise ValueError('会话搜索提供方超过了 '+str(搜索提供方调用上限)+' 次调用的工作预算')
                调用次数+=1
                请求游标=游标
                请求上限=页上限
                请求={'query':规范化,'eventFilters':[{'kind':'type','values':['user/message','assistant/message']},{'kind':'surface','values':['current']}],'limit':请求上限}
                if 请求游标 is not None:
                    请求['cursor']=请求游标
                try:
                    页=提供方.searchSessions(请求,{})
                except 会话查询上限非法:
                    if 请求游标 is None and 请求上限>1:
                        页上限=max(1,请求上限//2)
                        continue
                    raise
                except 会话查询游标过期:
                    if 请求游标 is not None:
                        授权.clear()
                        接受过的标识.clear()
                        见过游标.clear()
                        游标=None
                        continue
                    raise
                命中列表=页['items'] if 'items' in 页 and 页['items'] is not None else []
                if len(命中列表)>请求上限:
                    raise ValueError('会话搜索提供方返回了 '+str(len(命中列表))+' 项；上限是 '+str(请求上限))
                for 命中 in 命中列表:
                    if len(授权)>会话搜索结果上限:
                        continue
                    头标识=命中['header']['id']
                    最佳=命中['bestMatch']
                    if 头标识 not in 可见标识:
                        continue
                    if 最佳['sessionId']!=头标识 or 最佳['surface']!='current' or 最佳['type'] not in 消息类型 or 头标识 in 接受过的标识:
                        continue
                    接受过的标识.add(头标识)
                    授权.append({'sessionId':头标识,'snippet':截断码位(最佳['snippet'],会话搜索片段最大码点)})
                游标=页['nextCursor'] if 'nextCursor' in 页 else None
                if 游标 is not None:
                    if 游标 in 见过游标:
                        raise ValueError('会话搜索提供方重复了续查游标')
                    见过游标.add(游标)
                if len(授权)>会话搜索结果上限 or 游标 is None:
                    break
            return {'items':授权[:会话搜索结果上限],'hasMore':len(授权)>会话搜索结果上限}
        except 远程错误:
            raise#原样
        except Exception as 错误:
            raise 远程错误('gateway/internal','会话搜索失败：'+远程错误消息(错误),{})

    def _规范化查询(自身,查询):
        '修剪并校验搜索查询。缺席当空串，长度按码点比，拒绝文案仍写上游的 UTF-16 码元'
        规范化=str(查询 if 查询 is not None else '').strip()
        if 规范化=='':
            raise 远程错误('gateway/bad-request','会话搜索查询不得为空',{})
        if len(规范化)>会话搜索查询最大字节:
            raise 远程错误('gateway/bad-request','会话搜索查询最多包含 '+str(会话搜索查询最大字节)+' 个 UTF-16 码元',{})
        if '\0' in 规范化:
            raise 远程错误('gateway/bad-request','会话搜索查询不得包含 NUL',{})
        return 规范化

    def _冷摘要(自身,记录):
        '为冷会话构建摘要。没有列表元数据时 blank 为假。记录含 header 与可选 formatStatus'
        头=记录['header'] if isinstance(记录,dict) and 'header' in 记录 else 记录
        投影=自身._投影(头,None)
        元数据=投影['values']['sessionListMetadata'] if 投影 is not None and 'values' in 投影 and 'sessionListMetadata' in 投影['values'] else None
        条目={
            'sessionId':头['id'],
            'updatedAt':自身._更新时间(头,元数据),
            'agentAvailable':False,
            'running':False,
            'blank':元数据['blank'] if 元数据 is not None and 'blank' in 元数据 else False,
        }
        if isinstance(记录,dict) and 记录.get('formatStatus') is not None:
            条目['formatStatus']=记录['formatStatus']
        条目.update(自身._列表字段(头))
        if 投影 is not None:
            条目['projections']=投影
        return 条目

    def _投影(自身,头,会话):
        '读列表提示投影块。列失败时这一行仍返回，只是不带投影。头为 dict'
        try:
            if 会话 is None:
                种类='cached'
                缓存=自身._上下文.获取服务('sessionProjectionCache')
                块=None
                if 缓存 is not None:
                    块=缓存.缓存快照(头)
                    if 块 is None:
                        块=缓存.缓存前代标题(头)
            else:
                种类='sequenced'
                块=自身._上下文.sessionProjections.缓存快照(会话)
            if 块 is None:
                return None
            值列表=块['values'] if isinstance(块,dict) and 'values' in 块 else getattr(块,'values',None)
            if 值列表 is None or len(值列表)==0:
                return None
            序号=块['asOfSeq'] if isinstance(块,dict) else 块.asOfSeq
            return {'kind':种类,'asOfSeq':序号,'values':值列表}
        except Exception as 错误:
            自身._上下文.日志.警告(
                'api-session.list: "'+str(头['id'])+'" 的投影列失败；该行将不带它返回：'+str(错误),
            )
            return None

    def _更新时间(自身,头,元数据):
        '取列表排序时间。头与元数据为 dict'
        最近=0
        if 元数据 is not None and 'lastPromptAt' in 元数据 and 元数据['lastPromptAt'] is not None:
            最近=元数据['lastPromptAt']
        创建=头['createdAt'] if 'createdAt' in 头 and 头['createdAt'] is not None else 0
        return max(创建,最近)

    def _列表字段(自身,头):
        '投影头中的列表字段。头为 dict'
        结果={}
        if 'parentSession' in 头 and 头['parentSession'] is not None:
            结果['parentSessionId']=头['parentSession']
        if 'origin' in 头 and 头['origin'] is not None:
            结果['origin']=头['origin']
        if 'cwd' in 头 and 头['cwd'] is not None:
            结果['cwd']=头['cwd']
        return 结果
