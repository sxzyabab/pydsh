'启动前对配置智能体的校验：并行上限、输出令牌上限与精确身份冲突'
from __future__ import annotations
lazy from .异常 import 循环错误
lazy from .默认值 import 默认最大并行工具调用

__all__=['配置校验工具']

class 配置校验工具:
    '配置智能体与部署上限的校验工具'

    @staticmethod
    def 解析并行上限(原始上限:object)->int:
        '在所属配置边界解析部署级调度上限'
        上限=默认最大并行工具调用 if 原始上限 is None else 原始上限
        if isinstance(上限,bool) or not isinstance(上限,int) or 上限<1:
            raise 循环错误('maxParallelToolCalls 必须是正整数')#配置键不译
        return 上限

    @staticmethod
    def 断言智能体选项(选项:dict):
        '拒绝非正的输出 token 上限'
        最大令牌=选项['maxTokens'] if 'maxTokens' in 选项 else None
        if 最大令牌 is not None:
            if isinstance(最大令牌,bool) or not isinstance(最大令牌,int) or 最大令牌<=0:
                raise TypeError('智能体 maxTokens 必须是正整数')#字段键不译

    @staticmethod
    def 叠启动器身份(条目列表:list,身份表:object)->list:
        '把启动器拥有的身份叠到配置 Agent 上'
        if 身份表 is None:
            return 条目列表
        结果=[]
        for 条目 in 条目列表:
            配置id=条目['id']
            身份=身份表[配置id] if 配置id in 身份表 else None
            if 身份 is None:
                结果.append(条目)
                continue
            其余={}#剥掉 sessionId 与 resumeSessionId，只留启动器给的一个
            for 字段名 in 条目:
                if 字段名!='sessionId' and 字段名!='resumeSessionId':
                    其余[字段名]=条目[字段名]
            if 'resume' in 身份 and 身份['resume']:
                其余['resumeSessionId']=身份['id']
            else:
                其余['sessionId']=身份['id']
            结果.append(其余)
        return 结果

    @staticmethod
    def 校验配置智能体(条目列表:list):
        '在任何配置 Agent 启动之前拒绝自洽的身份冲突'
        精确身份={}#值是先占住该身份的配置 id
        for 条目 in 条目列表:
            配置id=条目['id']
            会话号=条目['sessionId'] if 'sessionId' in 条目 else None
            恢复号=条目['resumeSessionId'] if 'resumeSessionId' in 条目 else None
            有恢复=恢复号 is not None and 恢复号!=''
            if 会话号 is not None and 有恢复:
                raise 循环错误(f'智能体 "{配置id}": sessionId 与 resumeSessionId 只能给一个')#字段键不译
            精确=恢复号 if 有恢复 else 会话号
            if 精确 is None:
                continue
            先到=精确身份[精确] if 精确 in 精确身份 else None
            if 先到 is not None:
                raise 循环错误(f'智能体 "{先到}" 与 "{配置id}" 使用了重复的精确会话身份 "{精确}"')
            精确身份[精确]=配置id
