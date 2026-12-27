'捆绑的 Office 工作流与文件系统资源，用于文档编写与结构检查'
from __future__ import annotations
import os,re,yaml
from dataclasses import dataclass as 数据类
from dataclasses import replace as 替换
from typing import TYPE_CHECKING as 仅类型检查
from pydantic import BaseModel,ConfigDict,Field
from ..技能 import 捆绑技能排名
from ..技能 import 技能,技能调用策略,目录基址,技能提供方,技能提供方观察
from .异常 import 办公技能错误
from . import 异常
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..技能 import 查找选项,提供方控制

__all__=['技能_office插件','办公技能配置']

默认资源根=os.path.abspath(os.path.join(os.path.dirname(__file__),'资源'))


class 办公技能配置(BaseModel):
    'Office 技能的部署配置。缺席的键取随包资源目录，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    资源根:str=Field(默认资源根,alias='assetRoot',min_length=1,description='随包技能资源目录，必须是绝对路径')

技能名列表=('office-docx','office-pptx','office-xlsx')
前栏模式=re.compile(r'^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)')

@数据类(frozen=True)
class 办公技能文本:
    '一份 Office 技能拆出的描述与正文'
    描述:str
    正文:str

def 解析技能(原文:str,路径:str)->办公技能文本:
    '拆 frontmatter 与正文。缺描述则抛错'
    匹配=前栏模式.match(原文)
    if 匹配 is None:
        raise 办公技能错误('skill-office：'+路径+' 没有 YAML frontmatter')
    元数据=yaml.safe_load(匹配.group(1))
    描述=None
    if isinstance(元数据,dict) and 'description' in 元数据:
        描述=元数据['description']
    if not isinstance(描述,str) or len(描述)==0:
        raise 办公技能错误('skill-office：'+路径+' 没有 description')
    return 办公技能文本(描述,原文[匹配.end():].strip())

class 办公提供方(技能提供方):
    '三个随包 Office 技能'
    def __init__(自身,候选列表:list):
        '候选在安装时读好'
        super().__init__('dsh-office')
        自身.候选列表=候选列表

    def 列出(自身,选项:查找选项|None=None)->技能提供方观察:
        '固定三份'
        return 技能提供方观察(自身.候选列表,True)

    def 获取(自身,候选:技能,选项:查找选项|None=None)->技能:
        '按定位器再读一次正文'
        定位器=候选.定位器
        with open(定位器,'r',encoding='utf-8') as 文件:
            原文=文件.read()
        解析结果=解析技能(原文,定位器)
        return 替换(候选,描述=解析结果.描述,正文=解析结果.正文,排名=None,定位器=None)

class 技能_office插件:
    '向技能注册表登记 Office 技能'
    依赖=['skills']
    Config=办公技能配置

    def __init__(自身,上下文:上下文,配置值:办公技能配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '安装时读三份技能，再登记到 skills'
        上下文=自身.上下文
        资源根=自身.配置值.资源根
        if not os.path.isabs(资源根):
            raise 办公技能错误('skill-office：assetRoot 必须是绝对目录')
        检查器=os.path.join(资源根,'scripts','check_office.py')
        if not os.path.isfile(检查器):
            raise 办公技能错误('skill-office：assets 必须包含 scripts/check_office.py')

        #三份 SKILL.md 在此时读成候选，定位器留到获取时再读正文
        候选列表=[]
        for 技能名 in 技能名列表:
            目录=os.path.join(资源根,技能名)
            路径=os.path.join(目录,'SKILL.md')
            with open(路径,'r',encoding='utf-8') as 文件:
                原文=文件.read()
            解析结果=解析技能(原文,路径)
            候选列表.append(技能(
                技能名=技能名,
                描述=解析结果.描述,
                调用=技能调用策略(True,True),
                提供方名='dsh-office',
                来源='bundled',
                排名=捆绑技能排名,
                资源基址=目录基址(目录),
                定位器=路径,
                正文=解析结果.正文,
            ))
        def 构造(_控制:提供方控制|None=None)->办公提供方:
            '返回本提供方'
            return 办公提供方(候选列表)
        上下文.skills.登记提供方(构造)

default=技能_office插件
