'捆绑的 Office 工作流与文件系统资源，用于文档编写与结构检查'
from __future__ import annotations
lazy import os
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ..技能 import 技能,技能文件,固定来源,技能根,捆绑排名,来源随包
lazy from .异常 import 办公技能错误
lazy from . import 异常
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['技能_office插件','办公技能配置','办公技能库']

默认资源根=os.path.abspath(os.path.join(os.path.dirname(__file__),'资源'))
技能名列表=('office-docx','office-pptx','office-xlsx')


class 办公技能配置(BaseModel):
    'Office 技能的部署配置。缺席的键取随包资源目录，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    资源根:str=Field(默认资源根,alias='assetRoot',min_length=1,description='随包技能资源目录，必须是绝对路径')


def 办公技能库(资源根:str)->固定来源:
    '''三份随包 Office 技能。

    资源根下还有 scripts/ 之类的非技能目录，因此名字与路径都写死，不扫目录。
    '''
    def 读一份(名字:str)->技能:
        '这一份在资源根下的同名目录里'
        return 技能文件(os.path.join(资源根,名字,'SKILL.md')).读()

    return 固定来源({
        名字:(读一份,技能根(os.path.join(资源根,名字),来源随包,捆绑排名))
        for 名字 in 技能名列表
    },'skill-office')


class 技能_office插件:
    '向技能注册表登记 Office 技能'
    依赖=['skills']
    Config=办公技能配置

    def __init__(自身,上下文:上下文,配置值:办公技能配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '安装时校验资源根，再把来源登记到 skills'
        资源根=自身.配置值.资源根
        if not os.path.isabs(资源根):
            raise 办公技能错误('技能_office：资源根必须是绝对目录')
        检查器=os.path.join(资源根,'scripts','check_office.py')
        if not os.path.isfile(检查器):
            raise 办公技能错误('技能_office：资源根必须包含 scripts/check_office.py')
        库=办公技能库(资源根)
        自身.上下文.skills.登记来源(lambda 使失效: 库)


default=技能_office插件
