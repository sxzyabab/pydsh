from __future__ import annotations

__all__=['组树位置']


class 组树位置:
    '聊天节点在组树上的层次。层次越靠外，整组越先开口'
    深度={'exchange':0,'input':1,'turn':2,'process':3}

    @staticmethod
    def 在该层或更外(节点:dict,位置:str)->bool:
        '节点的组树位置是这一层，或比这一层更靠外'
        组树=节点.get('groupTree')
        if 组树 is None:
            return False
        return 组树位置.深度[组树]<=组树位置.深度[位置]
