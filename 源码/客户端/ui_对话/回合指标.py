'已结算助手步按回合汇总：首令牌延迟与解码吞吐'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=['回合指标工具']#仅中文公开名


@数据类(frozen=True)
class 步骤读数:
    '''一步的首令牌延迟、解码墙钟与输出令牌。
    没记下的部分是 None；解码只在一头一尾都有时间时才算得出来。'''
    首令牌毫秒:int|None
    解码毫秒:int|None
    输出令牌:object=None


@数据类
class 回合累计:
    '一个回合的累加器。首令牌取最早一步，解码与令牌逐项相加'
    首令牌毫秒:object=None
    解码毫秒:int=0
    输出令牌:int=0

    def 收下(自身,读数:步骤读数):
        '把一步的读数并进来'
        if 自身.首令牌毫秒 is None and 读数.首令牌毫秒 is not None:
            自身.首令牌毫秒=读数.首令牌毫秒
        if 读数.解码毫秒 is not None and 读数.输出令牌 is not None:
            自身.解码毫秒=自身.解码毫秒+读数.解码毫秒
            自身.输出令牌=自身.输出令牌+读数.输出令牌


class 回合指标工具:
    '已结算助手步的读数与按回合汇总'

    @staticmethod
    def 读步骤(节点:dict)->步骤读数:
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
        return 步骤读数(首令牌毫秒=首延迟,解码毫秒=解码,输出令牌=输出)

    @staticmethod
    def 派生(终态列表:object)->dict:
        '每回合的首令牌延迟取该回合最早一步，吞吐是整回合输出令牌除以解码墙钟'
        回合表={}
        for 节点 in 终态列表 if isinstance(终态列表,list) else []:
            if not isinstance(节点,dict):
                continue
            回合=节点.get('turn')
            if 回合 is None:
                continue
            累计=回合表.get(回合)
            if 累计 is None:
                累计=回合累计()
                回合表[回合]=累计
            累计.收下(回合指标工具.读步骤(节点))
        结果={}
        for 回合,累计 in 回合表.items():
            项={}
            if 累计.首令牌毫秒 is not None:
                项['ttftMs']=累计.首令牌毫秒
            if 累计.解码毫秒>0 and 累计.输出令牌>0:
                项['tokensPerSecond']=累计.输出令牌/(累计.解码毫秒/1000)
            if len(项)>0:
                结果[回合]=项
        return 结果

