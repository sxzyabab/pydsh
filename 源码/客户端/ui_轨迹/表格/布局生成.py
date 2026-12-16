from ..支撑.复制代码 import 压缩中断错误#界面渲染前的稳定标记
from .布局 import 包围用户轮次,预览内容,详情内容,摘要调用,摘要结果,挂用量,有限时间,时长秒,源块,结果当文本,详情结果,输入格详情#积木
from .布局展开 import 展开助手,展开子调用,带子调用,收束布局,组成布局条目#展开

__all__=['派生轨迹布局']

def 派生轨迹布局(输入):
    '把快照折成 turn → Message/Step 组，并展开单元格'
    #工具结果和仍在跑的调用合成一张表，并记下助手已经发出的 callId
    节点列表=输入.get('nodes') or []
    位置表=输入.get('eventLocations')
    流式=输入.get('partial')
    运行中=输入.get('runningCalls') or []
    请求列表=输入.get('requests') or []
    模式表=输入.get('callSchemas')
    结果表={}
    for 节点 in 节点列表:
        if isinstance(节点,dict) and 节点.get('kind')=='tool-result':
            结果表[节点.get('callId')]=节点
    调用表=dict(结果表)
    for 调用 in 运行中:
        if isinstance(调用,dict):
            调用表[调用.get('callId')]=调用
    已发出=set()
    for 节点 in 节点列表:
        if isinstance(节点,dict) and 节点.get('kind')=='assistant':
            for 块 in 节点.get('blocks') or []:
                if isinstance(块,dict) and 块.get('kind')=='tool-call':
                    已发出.add(块.get('callId'))
    #倒序记下每个节点后面的下一个助手，供用户消息找回合
    后续=[]
    助手=None
    for 节点 in reversed(节点列表):
        后续.append(助手)
        if isinstance(节点,dict) and 节点.get('kind')=='assistant':
            助手=节点
    后续.reverse()
    开始表={}
    for 结果 in 结果表.values():
        起点=有限时间(结果.get('callTime'))
        if 起点 is not None:
            开始表[结果.get('callId')]=起点
    for 调用 in 运行中:
        if not isinstance(调用,dict) or 调用.get('phase')=='preparing':
            continue
        起点=有限时间(调用.get('time'))
        if 起点 is not None:
            开始表[调用.get('callId')]=起点
    轮次表={}
    独立压缩=[]
    下标=0
    上一绝对=None
    最近助手轮=None

    def 桶(回合):
        '按回合取组桶，没有就建'
        已有=轮次表.get(回合)
        if 已有 is None:
            已有={'groups':[]}
            轮次表[回合]=已有
        return 已有

    def 推消息(回合,已铺):
        '并进 Message 组，没有则新开'
        组列表=桶(回合)['groups']
        最后=组列表[-1] if len(组列表)>0 else None
        if 最后 is not None and 最后['title']=='消息':
            最后['laid'].append(已铺)
            return
        组列表.append({'title':'消息','laid':[已铺]})

    def 推步骤(回合,步号,已铺列表):
        '并进 Step 组'
        if len(已铺列表)==0:
            return
        组列表=桶(回合)['groups']
        标题='第 '+str(步号)+' 步'
        for 组 in 组列表:
            if 组['title']==标题:
                组['laid'].extend(已铺列表)
                return
        组列表.append({'title':标题,'laid':list(已铺列表)})

    #请求、系统变更和压缩先铺进回合桶
    条目=组成布局条目(输入,节点列表,流式,运行中,请求列表)
    for 条目项 in 条目:
        if 条目项['kind']=='request':
            请求=条目项['request']
            下标+=1
            格={
                'index':下标,
                'kind':'message',
                'text':'',
                'sourceSeq':请求.get('startSeq'),
                'requestOnly':True,
                'timeSeconds':None if 请求.get('completedAt') is None else 时长秒(请求.get('completedAt'),请求.get('startedAt')),
                'startedAt':有限时间(请求.get('startedAt')),
            }
            if 请求.get('status')=='error':
                格['isError']=True
            推步骤(请求.get('turn'),请求.get('step'),[{'absTime':有限时间(请求.get('startedAt')),'cell':格}])
            完成=有限时间(请求.get('completedAt'))
            开始=有限时间(请求.get('startedAt'))
            上一绝对=完成 if 完成 is not None else 开始 if 开始 is not None else 上一绝对
            continue
        if 条目项['kind']=='system':
            变更=条目项['change']
            if 变更.get('kind')=='initial':
                回合号列表=[]
                for 节点 in 节点列表:
                    if isinstance(节点,dict) and 节点.get('kind')=='assistant' and 节点.get('turn',0)>0:
                        回合号列表.append(节点['turn'])
                if isinstance(流式,dict) and 流式.get('turn',0)>0:
                    回合号列表.append(流式['turn'])
                回合=1 if len(回合号列表)==0 else min(回合号列表)
            else:
                下一=None
                for 节点 in 节点列表:
                    if isinstance(节点,dict) and 节点.get('seq',0)>变更.get('seq',0) and 节点.get('kind')=='assistant' and 节点.get('step',0)>0:
                        下一=节点
                        break
                if isinstance(下一,dict):
                    回合=下一['turn']
                else:
                    回合=流式['turn'] if isinstance(流式,dict) else 1
            下标+=1
            格={
                'index':下标,
                'kind':'system',
                'text':{
                    'initial':'初始系统提示词',
                    'system':'系统提示词已更新',
                    'tools':'工具已更新',
                }.get(变更.get('kind'),'系统提示词和工具已更新'),
                'sourceSeq':变更.get('seq'),
                'timeSeconds':0,
                'startedAt':有限时间(变更.get('time')),
            }
            请求=条目项.get('request')
            if isinstance(请求,dict) and 请求.get('prompt') is not None:
                格['promptDetail']=请求['prompt']
            if 条目项.get('systemPrompt') is not None:
                格['systemPromptDetail']=条目项['systemPrompt']
            if 变更.get('previous') is not None:
                格['previousPromptDetail']=变更['previous']
            推消息(回合,{'absTime':有限时间(变更.get('time')),'cell':格})
            时刻=有限时间(变更.get('time'))
            上一绝对=时刻 if 时刻 is not None else 上一绝对
            continue
        if 条目项['kind']=='compaction':
            请求=条目项['request']
            原始=请求.get('rawOutput') if 请求.get('rawOutput') is not None else 请求.get('summary')
            思考=''
            if isinstance(原始,list):
                思考段=[]
                for 块 in 原始:
                    if isinstance(块,dict) and 块.get('type')=='reasoning' and isinstance(块.get('text'),str):
                        思考段.append(块['text'])
                思考='\n'.join(思考段)
            下标+=1
            if 请求.get('status')=='running':
                文本='正在压缩上下文…'
            elif 请求.get('status')=='error':
                if 请求.get('error')==压缩中断错误:
                    文本='上下文压缩在完成前被中断。'
                elif 请求.get('error') is not None:
                    文本=请求['error']
                else:
                    文本='上下文压缩失败'
            elif 请求.get('summary') is None:
                文本='上下文已压缩'
            else:
                文本=''
            格={
                'index':下标,
                'kind':'compacted',
                'text':文本,
                'sourceSeq':请求.get('startSeq'),
                'timeSeconds':None if 请求.get('completedAt') is None else 时长秒(请求.get('completedAt'),请求.get('startedAt')),
                'startedAt':有限时间(请求.get('startedAt')),
            }
            if 请求.get('status')=='complete' and 请求.get('summary') is not None:
                预览=预览内容(请求['summary'])
                if 预览 is not None:
                    格['previewMarkdown']=预览
            if 请求.get('summary') is not None:
                格['outputDetail']=详情内容(请求['summary'])
                格['outputBlocks']=[源块(块) for 块 in 请求['summary']]
            if 思考!='':
                格['thinkingDetail']=思考
            if isinstance(原始,list):
                格['sourceBlocks']=[源块(块) for 块 in 原始]
            if 请求.get('status')=='error':
                格['isError']=True
            挂用量(格,请求.get('usage') if isinstance(请求.get('usage'),dict) else None)
            压缩桶={'groups':[{'title':'压缩 '+str(请求.get('startSeq')),'laid':[{'absTime':有限时间(请求.get('startedAt')),'cell':格}]}]}
            if 请求.get('turn') is None:
                独立压缩.append(压缩桶)
            else:
                桶(请求['turn'])['groups'].extend(压缩桶['groups'])
            完成=有限时间(请求.get('completedAt'))
            开始=有限时间(请求.get('startedAt'))
            上一绝对=完成 if 完成 is not None else 开始 if 开始 is not None else 上一绝对
            continue
        #用户、转向、助手、上下文，以及助手没发出的工具结果
        节点=条目项['node']
        节点下标=条目项['nodeIndex']
        if not isinstance(节点,dict):
            continue
        if 节点.get('kind')=='user':
            回合=包围用户轮次(后续[节点下标] if 节点下标<len(后续) else None,流式,最近助手轮)
            下标+=1
            格={'index':下标,'kind':'user','opensTurn':True}
            格.update(输入格详情(节点))
            推消息(回合,{'absTime':有限时间(节点.get('time')),'cell':格})
            时刻=有限时间(节点.get('time'))
            上一绝对=时刻 if 时刻 is not None else 上一绝对
            continue
        if 节点.get('kind')=='steering':
            后续助手=后续[节点下标] if 节点下标<len(后续) else None
            位置=None if 位置表 is None else 位置表.get(节点.get('seq'))
            if isinstance(位置,dict) and 位置.get('kind')=='step':
                回合=位置.get('turn',{}).get('turn') if isinstance(位置.get('turn'),dict) else None
                步号=位置.get('step',{}).get('step') if isinstance(位置.get('step'),dict) else None
                安放={'turn':回合,'step':步号}
            else:
                定位回合=位置['turn']['turn'] if isinstance(位置,dict) and 位置.get('kind')=='turn' and isinstance(位置.get('turn'),dict) else None
                if 后续助手 is not None and (定位回合 is None or 后续助手.get('turn')==定位回合):
                    安放={'turn':后续助手['turn']}
                    if 后续助手.get('step',0)>0:
                        安放['step']=后续助手['step']
                elif isinstance(流式,dict) and (定位回合 is None or 流式.get('turn')==定位回合):
                    安放={'turn':流式['turn']}
                    if 流式.get('step',0)>0:
                        安放['step']=流式['step']
                elif 定位回合 is not None:
                    安放={'turn':定位回合}
                else:
                    安放={'turn':1 if 最近助手轮 is None else 最近助手轮}
            下标+=1
            格={'index':下标,'kind':'user'}
            格.update(输入格详情(节点))
            已铺={'absTime':有限时间(节点.get('time')),'cell':格}
            if 'step' not in 安放:
                推消息(安放['turn'],已铺)
            else:
                组列表=桶(安放['turn'])['groups']
                标题='第 '+str(安放['step'])+' 步'
                已有=None
                for 组 in 组列表:
                    if 组['title']==标题:
                        已有=组
                        break
                if 已有 is None:
                    组列表.append({'title':标题,'laid':[已铺]})
                else:
                    请求位=-1
                    for 位,项 in enumerate(已有['laid']):
                        if 项['cell'].get('requestOnly'):
                            请求位=位
                            break
                    if 请求位==-1:
                        已有['laid'].append(已铺)
                    else:
                        已有['laid'][请求位:请求位]=[已铺]
            时刻=有限时间(节点.get('time'))
            上一绝对=时刻 if 时刻 is not None else 上一绝对
            continue
        if 节点.get('kind')=='assistant':
            已铺列表=带子调用(展开助手(节点,下标+1,上一绝对,结果表,开始表,调用表,False,None))
            if 节点.get('step',0)>0:
                推步骤(节点.get('turn'),节点.get('step'),已铺列表)
            else:
                for 已铺 in 已铺列表:
                    推消息(节点.get('turn'),已铺)
            if len(已铺列表)>0:
                下标=已铺列表[-1]['cell']['index']
            时刻=有限时间(节点.get('time'))
            上一绝对=时刻 if 时刻 is not None else 上一绝对
            最近助手轮=节点.get('turn')
            continue
        if 节点.get('kind')=='context':
            回合=包围用户轮次(后续[节点下标] if 节点下标<len(后续) else None,流式,最近助手轮)
            下标+=1
            格={'index':下标,'kind':'context'}
            格.update(输入格详情(节点))
            推消息(回合,{'absTime':有限时间(节点.get('time')),'cell':格})
            时刻=有限时间(节点.get('time'))
            上一绝对=时刻 if 时刻 is not None else 上一绝对
            continue
        if 节点.get('kind')=='compaction':
            时刻=有限时间(节点.get('time'))
            上一绝对=时刻 if 时刻 is not None else 上一绝对
            continue
        if 节点.get('kind')=='tool-result' and 节点.get('callId') not in 已发出:
            调用=节点.get('call')
            工具名=调用.get('name') if isinstance(调用,dict) else None
            预览=摘要结果(节点)
            下标+=1
            格={
                'index':下标,
                'kind':'tool',
                'sourceSeq':节点.get('seq'),
                'outputDetail':详情结果(节点),
                'outputBlocks':[源块(块) for 块 in 节点.get('content') or []],
                'callId':节点.get('callId'),
                'isError':节点.get('isError'),
                'timeSeconds':时长秒(节点.get('time'),节点.get('callTime')),
                'startedAt':有限时间(节点.get('callTime')),
            }
            if isinstance(调用,dict):
                格.update(摘要调用(调用.get('name') or '',调用.get('argsRaw') or ''))
                格['inputDetail']=调用.get('argsRaw')
            else:
                格.update(结果当文本(预览))
            格.update(预览)
            已铺列表=[{
                'absTime':有限时间(节点.get('callTime') if 节点.get('callTime') is not None else 节点.get('time')),
                'callId':节点.get('callId'),
                'subCalls':节点.get('subCalls'),
                'cell':格,
            }]
            if 工具名 is not None:
                已铺列表[0]['toolName']=工具名
            for 已铺 in 展开子调用(节点.get('subCalls'),下标):
                已铺列表.append(已铺)
                下标=已铺['cell']['index']
            推步骤(0,1,已铺列表)
            时刻=有限时间(节点.get('time'))
            上一绝对=时刻 if 时刻 is not None else 上一绝对
    #流式助手和还没出现过的运行中调用最后补上
    if isinstance(流式,dict):
        假={'kind':'assistant','seq':9007199254740991,'time':0,'turn':流式.get('turn'),'step':流式.get('step'),'blocks':流式.get('blocks') or []}
        已铺列表=带子调用(展开助手(假,下标+1,上一绝对,结果表,开始表,调用表,True,流式.get('timing')))
        if 流式.get('step',0)>0:
            推步骤(流式.get('turn'),流式.get('step'),已铺列表)
        else:
            for 已铺 in 已铺列表:
                推消息(流式.get('turn'),已铺)
        if len(已铺列表)>0:
            下标=已铺列表[-1]['cell']['index']
    见过=set()
    for 桶项 in 轮次表.values():
        for 组 in 桶项['groups']:
            for 已铺 in 组['laid']:
                if 已铺.get('callId') is not None:
                    见过.add(已铺['callId'])
    for 调用 in 运行中:
        if not isinstance(调用,dict) or 调用.get('phase')=='preparing' or 调用.get('callId') in 见过:
            continue
        下标+=1
        格={'index':下标,'kind':'tool','callId':调用.get('callId'),'timeSeconds':None,'startedAt':有限时间(调用.get('time'))}
        格.update(摘要调用(调用.get('name') or '',调用.get('argsRaw') or ''))
        格['inputDetail']=调用.get('argsRaw')
        已铺列表=[{'absTime':None,'toolName':调用.get('name'),'callId':调用.get('callId'),'subCalls':调用.get('subCalls'),'cell':格}]
        for 已铺 in 展开子调用(调用.get('subCalls'),下标):
            已铺列表.append(已铺)
            下标=已铺['cell']['index']
        if 调用.get('step',0)>0:
            推步骤(调用.get('turn'),调用.get('step'),已铺列表)
        else:
            for 已铺 in 已铺列表:
                推消息(调用.get('turn'),已铺)
    return 收束布局(轮次表,独立压缩,模式表)
