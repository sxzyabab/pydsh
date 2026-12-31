'会话级反馈的类别和一条评语'
lazy from dataclasses import dataclass as 数据类
__all__=['反馈类别表','反馈记录']

反馈类别表=(
    'task-result',
    'instruction-following',
    'product-interaction',
    'service-stability',
    'resource-cost',
    'security-privacy-permission',
    'other',
)#耐久日志里的类别，顺序即产品面的展示顺序

@数据类
class 反馈记录:
    '一条人写的会话评语。正文可以带空白，记录时再修剪。类别可以缺席'
    正文:str=None
    类别:str=None
