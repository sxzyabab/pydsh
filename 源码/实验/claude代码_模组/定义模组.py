'把一份 Claude Code 模组的 register 包成 DSH 插件'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ...依赖.cordis import 上下文

def 选项值合法(候选:object)->bool:
    '配置值只允许字符串、数字、布尔，或字符串列表'
    if isinstance(候选,bool) or isinstance(候选,str):
        return True
    if isinstance(候选,(int,float)):#数字；布尔已在上面分开
        return True
    if isinstance(候选,list) and all(isinstance(文本项,str) for 文本项 in 候选):
        return True
    return False

class 模组配置模式:
    '模组 options：键任意，值只能是选项值'
    def 校验数据(自身,数据:dict|None=None)->dict:
        '缺省是空对象；非法值在挂载时失败'
        if 数据 is None:
            return {}
        if not isinstance(数据,dict):
            raise ValueError('模组配置必须是对象')
        for 字段名,字段值 in 数据.items():
            if not isinstance(字段名,str) or not 选项值合法(字段值):
                raise ValueError('模组配置的值只能是字符串、数字、布尔或字符串列表')
        return dict(数据)

配置模式=模组配置模式()#各模组插件共用

def 定义模组(规格:dict)->object:
    '包成插件。组合里的 config 叠在 userConfig 上，成为 register 收到的 options'
    用户配置=dict(规格['userConfig']) if isinstance(规格.get('userConfig'),dict) else {}
    定义={'name':规格['name'],'options':dict(用户配置),'register':规格['register']}
    if 规格.get('version') is not None:
        定义['version']=规格['version']
    if 规格.get('root') is not None:
        定义['root']=规格['root']
    插件名='claude-code-mod-'+规格['name']

    def 应用(上下文:上下文,配置值:dict|None=None)->可调用:
        '挂上这份模组。register 抛错就让这次挂载失败，拆除器由桥返回'
        合并=dict(用户配置)
        if isinstance(配置值,dict):
            合并.update(配置值)
        挂上={**定义,'options':dict(合并)}
        return 上下文.claudeCodeMods.添加(挂上)

    class 模组插件:
        'Cordis 按属性读取的插件对象'
        name=插件名
        依赖=['claudeCodeMods']#等桥服务
        Config=配置模式
        definition=定义#测试与桥读取的定义
        apply=应用

    return 模组插件()

__all__=['定义模组','模组配置模式']
