'协议标识到产品名的对照'
from __future__ import annotations
lazy from dataclasses import dataclass

__all__=['协议标注']


@dataclass(frozen=True)
class 协议标注表:
    '协议标识与产品名的对照。表里没有的协议仍显示设置里的标识'
    条目:tuple=(
        ('openai-completions','OpenAI Chat Completions'),
        ('openai-responses','OpenAI Responses'),
        ('anthropic-messages','Anthropic Messages'),
    )

    def 取(自身,协议:str)->str:
        '选择器上的协议产品名'
        for 标识,产品名 in 自身.条目:
            if 标识==协议:
                return 产品名
        return 协议


协议标注=协议标注表().取#包内一直按这个名字调用
