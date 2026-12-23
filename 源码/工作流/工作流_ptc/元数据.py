'按工作流元数据合同校验调用方提供的 JSON，按名拒绝每一处违规'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from ..工作流 import 工作流元数据非法
from ..工作流 import 工作流元数据,工作流阶段

__all__=['校验元数据','元数据到宾客']

@数据类(frozen=True)
class 元数据形态:
    '形态校验的内部结果。meta 仍是宾客认的英文字典，没有则为空'
    违规:list
    元数据:dict=None

元数据字段=frozenset(('name','description','whenToUse','phases'))
阶段字段=frozenset(('title','detail','provider','model'))

def 校验元数据形态(元数据:object)->元数据形态:
    """收集一个元数据值的形态违规（按缝约定是普通 JSON 数据）。
    规范化 meta 仍是英文字典
    """
    #不是对象就停，只报这一条
    违规=[]
    if type(元数据) is not dict:
        return 元数据形态(['meta 必须是对象'])
    #未知字段，以及空的 name、description
    for 字段名 in 元数据.keys():
        if 字段名 not in 元数据字段:
            违规.append('meta.'+字段名+' is not a recognized field (name/description/whenToUse/phases)')
    名=元数据['name'] if 'name' in 元数据 else None
    if type(名) is not str or len(名)==0:
        违规.append('meta.name 必须是非空字符串')
    描述=元数据['description'] if 'description' in 元数据 else None
    if type(描述) is not str or len(描述)==0:
        违规.append('meta.description 必须是非空字符串')
    #whenToUse 与每一项 phase；尚无别的违规才收下阶段
    if 'whenToUse' in 元数据 and 元数据['whenToUse'] is not None and type(元数据['whenToUse']) is not str:
        违规.append('meta.whenToUse 必须是字符串')
    阶段表=[]
    if 'phases' in 元数据 and 元数据['phases'] is not None:
        阶段值=元数据['phases']
        if type(阶段值) is not list:
            违规.append('meta.phases 必须是数组')
        else:
            下标=0
            while 下标<len(阶段值):
                阶段=阶段值[下标]
                if type(阶段) is not dict:
                    违规.append('meta.phases['+str(下标)+'] 必须是对象')
                    下标+=1
                    continue
                for 字段名 in 阶段.keys():
                    if 字段名 not in 阶段字段:
                        违规.append('meta.phases['+str(下标)+'].'+字段名+' is not a recognized field')
                标题=阶段['title'] if 'title' in 阶段 else None
                if type(标题) is not str or len(标题)==0:
                    违规.append('meta.phases['+str(下标)+'].title 必须是非空字符串')
                if 'detail' in 阶段 and 阶段['detail'] is not None and type(阶段['detail']) is not str:
                    违规.append('meta.phases['+str(下标)+'].detail 必须是字符串')
                if 'provider' in 阶段 and 阶段['provider'] is not None and type(阶段['provider']) is not str:
                    违规.append('meta.phases['+str(下标)+'].provider 必须是字符串')
                if 'model' in 阶段 and 阶段['model'] is not None and type(阶段['model']) is not str:
                    违规.append('meta.phases['+str(下标)+'].model 必须是字符串')
                if len(违规)==0:
                    一条={'title':标题}
                    if 'detail' in 阶段 and 阶段['detail'] is not None:
                        一条['detail']=阶段['detail']
                    if 'provider' in 阶段 and 阶段['provider'] is not None:
                        一条['provider']=阶段['provider']
                    if 'model' in 阶段 and 阶段['model'] is not None:
                        一条['model']=阶段['model']
                    阶段表.append(一条)
                下标+=1
    #有违规只交违规表，否则交规范化 meta
    if len(违规)>0:
        return 元数据形态(违规)
    规范化={'name':名,'description':描述}
    if 'whenToUse' in 元数据 and 元数据['whenToUse'] is not None:
        规范化['whenToUse']=元数据['whenToUse']
    if 'phases' in 元数据 and 元数据['phases'] is not None:
        规范化['phases']=阶段表
    return 元数据形态(违规,规范化)

def 元数据到宾客(元数据:工作流元数据)->dict:
    '宾客进程只吃英文键的 JSON。阶段按原顺序带上'
    结果={'name':元数据.名称,'description':元数据.描述}
    if 元数据.适用 is not None:
        结果['whenToUse']=元数据.适用
    if 元数据.阶段 is not None:
        阶段表=[]
        for 条 in 元数据.阶段:
            一项={'title':条.标题}
            if 条.细节 is not None:
                一项['detail']=条.细节
            if 条.提供方 is not None:
                一项['provider']=条.提供方
            if 条.模型 is not None:
                一项['model']=条.模型
            阶段表.append(一项)
        结果['phases']=阶段表
    return 结果

def 校验元数据(元数据载荷:dict)->工作流元数据:
    '点名每一处违规。返回的是拷贝，不别名调用方对象'
    结果=校验元数据形态(元数据载荷)
    if 结果.元数据 is None:
        raise 工作流元数据非法('invalid meta: '+'; '.join(结果.违规))
    原始=结果.元数据
    阶段=None
    if 'phases' in 原始:
        阶段=[]
        for 条 in 原始['phases']:
            阶段.append(工作流阶段(
                条['title'],
                条['detail'] if 'detail' in 条 else None,
                条['provider'] if 'provider' in 条 else None,
                条['model'] if 'model' in 条 else None,
            ))
        阶段=tuple(阶段)
    适用=原始['whenToUse'] if 'whenToUse' in 原始 else None
    return 工作流元数据(原始['name'],原始['description'],适用,阶段)
