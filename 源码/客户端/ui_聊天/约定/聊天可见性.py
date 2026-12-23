from __future__ import annotations

__all__=['聊天可见性']


class 聊天可见性:
    '聊天节点该不该进可见行。系统提示、普通上下文、权限命令不进'
    @staticmethod
    def 是可见(节点:dict)->bool:
        '带工具变更的上下文仍留通知行'
        if 节点.get('visibility')!='visible':
            return False
        种类=节点.get('kind')
        if 种类=='system-prompt':
            return False
        if 种类=='context':
            数据=节点.get('data') if isinstance(节点.get('data'),dict) else {}
            内容=数据.get('content') if isinstance(数据.get('content'),list) else []
            for 块 in 内容:
                if isinstance(块,dict) and 块.get('type') in ('tool-addition','tool-removal'):
                    return True
            return False
        if 种类=='command':
            数据=节点.get('data') if isinstance(节点.get('data'),dict) else {}
            if 数据.get('name')=='permission':
                return False
        return True
