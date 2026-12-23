'GitLab 提供方的写入角色：合并、评审写入、检查重跑、请评审与变基'
from __future__ import annotations
from ...代码托管 import 托管失败,托管已变,成结果
from ..读取.总览 import (
    重跑检查 as 执行重跑检查,
    请求评审 as 执行请求评审,
    评审候选人 as 执行评审候选人,
    更新分支 as 执行更新分支,
)
from ..支撑.网址 import 核对项目,合并请求路径
from ..写入与评审.写入 import 提交gitlab评审,写入gitlab评审

__all__=['提供方写入']

class 提供方写入:
    'GitLab 提供方的写入角色，与 提供方读取 合成 gitlab提供方'
    def 标为可评审(自身,引用:dict,信号:object=None)->托管失败|None:
        拒=自身.可写(引用,None)
        if 拒 is not None:
            return 拒
        查询='mutation($path: ID!, $iid: String!) { mergeRequestSetDraft(input: { projectPath: $path, iid: $iid, draft: false }) { errors } }'
        写出=自身.接口.变更(引用['repository']['host'],查询,{'path':核对项目(引用),'iid':str(引用['number'])},'mergeRequestSetDraft',信号)
        if isinstance(写出,托管失败):
            return 写出
        return None

    def 合并(自身,引用:dict,请求:dict,信号:object=None)->托管失败|None:
        拒=自身.可写(引用,请求['headSha'])
        if 拒 is not None:
            return 拒
        写出=自身.接口.写入(引用['repository']['host'],[
            '-X','PUT',合并请求路径(引用)+'/merge','-f','sha='+请求['headSha'],
            '-F','squash='+('true' if 请求.get('method')=='squash' else 'false'),
        ],信号)
        if 写出['ok']:
            return None
        if 写出.get('status')==409:
            return 托管已变(写出['failure'].消息)
        return 写出['failure']

    def 提交评审(自身,引用:dict,请求:dict,信号:object=None)->dict:
        拒=自身.可写(引用,请求['headSha'])
        if 拒 is not None:
            return 成结果(拒)
        return 提交gitlab评审(自身.接口,自身.文件表(引用,信号),引用,请求,信号)

    def 写入评审(自身,引用:dict,写入:dict,信号:object=None)->dict:
        拒=自身.可写(引用,写入['headSha'])
        if 拒 is not None:
            return 成结果(拒)
        return 写入gitlab评审(自身.接口,自身.文件表(引用,信号),引用,写入,信号)

    def 重跑检查(自身,引用:dict,请求:dict,信号:object=None)->dict|托管失败|None:
        拒=自身.可写(引用,请求['headSha'])
        if 拒 is not None:
            return 拒
        return 执行重跑检查(自身.接口,lambda:自身.抓取检查(引用,信号),引用,请求,信号)

    def 请求评审(自身,引用:dict,请求:dict,信号:object=None)->dict|托管失败|None:
        拒=自身.可写(引用,None)
        if 拒 is not None:
            return 拒
        return 执行请求评审(自身.接口,引用,请求,信号)

    def 评审候选人(自身,引用:dict,查询:str,信号:object=None)->list|dict|托管失败:
        失败=自身.宿主失败(引用['repository']['host'])
        if 失败 is not None:
            return 失败
        return 执行评审候选人(自身.接口,引用,查询,信号)

    def 更新分支(自身,引用:dict,请求:dict,信号:object=None)->dict|托管失败|None:
        拒=自身.可写(引用,请求['headSha'])
        if 拒 is not None:
            return 拒
        return 执行更新分支(自身.接口,引用,请求,信号)
