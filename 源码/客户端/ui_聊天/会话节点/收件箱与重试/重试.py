from __future__ import annotations
lazy from ...异常 import 聊天错误
lazy from ..节点工厂 import 聊天节点工具

__all__=['重试定义']


class 重试位置:
    '重试卡片的边界关闭判断'
    @staticmethod
    def 已关闭(位置:object)->bool:
        '所属步骤或回合已经关闭，排队中的重试就取消'
        if not isinstance(位置,dict):
            return False
        if 位置.get('kind')=='step':
            步=位置.get('step') if isinstance(位置.get('step'),dict) else {}
            if 步.get('status')=='closed':
                return True
        if 位置.get('kind') in ('step','turn'):
            回合=位置.get('turn') if isinstance(位置.get('turn'),dict) else {}
            if 回合.get('status')=='closed':
                return True
        return False


class 重试节点构造:
    '一次排队中的模型重试'
    @staticmethod
    def 排队节点(匹配项:object)->dict|None:
        'llm/retry 折成一次排队中的尝试'
        事件=匹配项.get('event') if isinstance(匹配项,dict) else None
        if not isinstance(事件,dict) or 事件.get('type')!='llm/retry':
            return None
        数据=事件.get('data') if isinstance(事件.get('data'),dict) else {}
        节点={
            'kind':'model-retry',
            'seq':事件.get('seq'),
            'time':事件.get('time'),
            'retryState':'scheduled',
        }
        节点.update(数据)
        return 节点


class 重试会话节点:
    '模型重试在会话节点生命周期上的钩子'
    @staticmethod
    def 重试匹配(事件:dict)->dict|None:
        '同一次 retryId 的排队和开始'
        if 事件.get('type')=='llm/retry':
            数据=事件.get('data') if isinstance(事件.get('data'),dict) else {}
            标识=数据.get('retryId')
            if not isinstance(标识,str) or 标识=='':
                return None
            return {'id':标识,'role':'start' if 数据.get('retry')==1 else 'update'}
        if 事件.get('type')=='llm/retry-started':
            数据=事件.get('data') if isinstance(事件.get('data'),dict) else {}
            标识=数据.get('retryId')
            if isinstance(标识,str) and 标识!='':
                return {'id':标识,'role':'update'}
            return None
        return None

    @staticmethod
    def 重试开始(上下文:object,匹配项:object)->dict:
        '第一次排队建立尝试列表'
        节点=重试节点构造.排队节点(匹配项)
        if 节点 is None:
            raise 聊天错误('model-retry start requires a valid llm/retry event')
        return {'turn':节点.get('turn'),'step':节点.get('step'),'attempts':[节点]}

    @staticmethod
    def 重试更新(上下文:dict,匹配项:object)->dict:
        '再排队就追加。开始事件把对应次数标成已开始'
        状态=上下文.get('state') if isinstance(上下文.get('state'),dict) else {}
        事件=匹配项.get('event') if isinstance(匹配项,dict) else None
        if isinstance(事件,dict) and 事件.get('type')=='llm/retry':
            节点=重试节点构造.排队节点(匹配项)
            if 节点 is None:
                return 状态
            下一=dict(状态)
            尝试=list(状态.get('attempts') if isinstance(状态.get('attempts'),list) else [])
            尝试.append(节点)
            下一['attempts']=尝试
            return 下一
        if not isinstance(事件,dict) or 事件.get('type')!='llm/retry-started':
            return 状态
        次数=事件.get('data',{}).get('retry') if isinstance(事件.get('data'),dict) else None
        下一=dict(状态)
        新尝试=[]
        for 尝试 in 状态.get('attempts') if isinstance(状态.get('attempts'),list) else []:
            if isinstance(尝试,dict) and 尝试.get('retry')==次数:
                副本=dict(尝试)
                副本['retryState']='started'
                新尝试.append(副本)
            else:
                新尝试.append(尝试)
        下一['attempts']=新尝试
        return 下一

    @staticmethod
    def 重试建视图(上下文:dict)->dict|None:
        '最后一次如果还在排队且边界已关，标成已取消'
        状态=上下文.get('state')
        if not isinstance(状态,dict) or not isinstance(状态.get('attempts'),list) or len(状态['attempts'])==0:
            return None

        #位置取起点，没有就取第一笔匹配
        起点=上下文.get('start') if isinstance(上下文.get('start'),dict) else None
        匹配=上下文.get('matches') if isinstance(上下文.get('matches'),list) else []
        if isinstance(起点,dict) and isinstance(起点.get('location'),dict):
            位置=起点['location']
        elif len(匹配)>0 and isinstance(匹配[0],dict) and isinstance(匹配[0].get('location'),dict):
            位置=匹配[0]['location']
        else:
            位置={'kind':'unresolved'}

        #取消只改最后一次，前面的尝试原样留下
        原尝试=状态['attempts']
        尝试=[]
        下标=0
        for 项 in 原尝试:
            if (
                下标==len(原尝试)-1
                and isinstance(项,dict)
                and 项.get('retryState')=='scheduled'
                and 重试位置.已关闭(位置)
            ):
                副本=dict(项)
                副本['retryState']='cancelled'
                尝试.append(副本)
            else:
                尝试.append(项)
            下标+=1

        #卡片锚落在第一次尝试上
        当前=尝试[-1]
        if not isinstance(当前,dict):
            return None
        首=尝试[0] if isinstance(尝试[0],dict) else {}
        锚=首.get('seq') if 首.get('seq') is not None else 当前.get('seq')
        return 聊天节点工具.构造(
            上下文,'model-retry',锚,{'attempts':尝试,'current':当前},
            {'groupTree':'process'})

重试定义={
    'kind':'model-retry',
    'target':'chat',
    'match':重试会话节点.重试匹配,
    'start':重试会话节点.重试开始,
    'update':重试会话节点.重试更新,
    'buildViewNode':重试会话节点.重试建视图,
}
