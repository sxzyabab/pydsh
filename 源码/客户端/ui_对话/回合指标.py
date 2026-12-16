'已结算助手步按回合汇总：首令牌延迟与解码吞吐'
__all__=['派生回合指标']#仅中文公开名

def _步骤读数(节点):
    '一步的首令牌延迟、解码墙钟与输出令牌。没记下的部分是 None'
    时机=节点.get('timing')
    首延迟=None
    解码=None
    if isinstance(时机,dict) and 时机.get('stepStartTime') is not None and 时机.get('firstTokenTime') is not None:
        首延迟=max(0,时机['firstTokenTime']-时机['stepStartTime'])
    if isinstance(时机,dict) and 时机.get('firstTokenTime') is not None and 时机.get('completedTime') is not None:
        解码=max(0,时机['completedTime']-时机['firstTokenTime'])
    输出=None
    用量=节点.get('usage')
    if isinstance(用量,dict):
        值=用量.get('outputTokens')
        if isinstance(值,(int,float)) and not isinstance(值,bool) and 值==值 and 值>=0:
            输出=值
    return 首延迟,解码,输出

def 派生回合指标(终态列表):
    '每回合的首令牌延迟取该回合最早一步，吞吐是整回合输出令牌除以解码墙钟'
    回合表={}
    for 节点 in 终态列表 if isinstance(终态列表,list) else []:
        if not isinstance(节点,dict):
            continue
        回合=节点.get('turn')
        if 回合 is None:
            continue
        首延迟,解码,输出=_步骤读数(节点)
        累计=回合表.get(回合)
        if 累计 is None:
            累计={'首令牌':None,'解码毫秒':0,'输出令牌':0}
            回合表[回合]=累计
        if 累计['首令牌'] is None and 首延迟 is not None:
            累计['首令牌']=首延迟
        if 解码 is not None and 输出 is not None:
            累计['解码毫秒']=累计['解码毫秒']+解码
            累计['输出令牌']=累计['输出令牌']+输出
    结果={}
    for 回合,累计 in 回合表.items():
        项={}
        if 累计['首令牌'] is not None:
            项['ttftMs']=累计['首令牌']
        if 累计['解码毫秒']>0 and 累计['输出令牌']>0:
            项['tokensPerSecond']=累计['输出令牌']/(累计['解码毫秒']/1000)
        if len(项)>0:
            结果[回合]=项
    return 结果
