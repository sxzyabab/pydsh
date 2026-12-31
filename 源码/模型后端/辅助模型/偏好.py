'''配置档默认与各任务独立行的共用字段定义。'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=['槽位前缀','精确路由模式','推理力度模式','路由']

槽位前缀='auxiliary-model-'#任务的偏好行在声明名前面加这个前缀

精确路由模式={
    'type':'object',
    'properties':{'provider':{'type':'string','minLength':1},'model':{'type':'string','minLength':1}},
    'required':['provider','model'],
    'additionalProperties':False,
}

推理力度模式={'type':'string','minLength':1}#省略表示交给任务的继承政策


@数据类(frozen=True)
class 路由:
    '一条精确的提供方与模型'
    提供方:str
    模型:str
