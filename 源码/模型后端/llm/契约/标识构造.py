'dsh-llm 拥有的标识：工具调用关联与提供方请求诊断'
from __future__ import annotations

__all__=('标识构造工具',)#仅中文公开名

class 标识构造工具:
    '把普通字符串标成各领域标识的恒等构造'
    @staticmethod
    def 消息标识(标识:str)->str:
        '把字符串标成消息标识'
        return 标识#恒等，仅作标识构造

    @staticmethod
    def 调用标识(标识:str)->str:
        '把字符串标成工具调用关联标识'
        return 标识#恒等，仅作标识构造

    @staticmethod
    def 提供方请求标识(标识:str)->str:
        '把提供方签发的请求标识原样标成提供方请求标识'
        return 标识#恒等，仅作标识构造

    @staticmethod
    def 尝试标识(标识:str)->str:
        '把循环拥有的流式尝试标识原样标成尝试标识'
        return 标识#恒等，仅作标识构造

    @staticmethod
    def 推理力度标识(标识:str)->str:
        '把适配器拥有的推理力度标识原样标成推理力度标识'
        return 标识#恒等，仅作标识构造
