'打包的飞书入口技能'
import os,re

__all__=['飞书技能提供方','入口路径']

前言=re.compile(r'^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)')
入口路径=os.path.join(os.path.dirname(__file__),'技能','feishu','SKILL.md')
资源说明='内嵌的 lark-cli 指南；用已加载技能给出的 skills 读取命令打开它们。'

class 飞书技能提供方:
    '列出打包入口，不跑 lark-cli'
    def __init__(自身,入口=None):
        if 入口 is None:
            入口=入口路径
        原始=open(入口,encoding='utf-8').read()
        匹配=前言.match(原始)
        if 匹配 is None:
            raise RuntimeError('feishu：'+入口+' 没有 YAML frontmatter')
        元={}
        for 行 in 匹配.group(1).splitlines():
            if ':' in 行:
                键,值=行.split(':',1)
                元[键.strip()]=值.strip().strip('"').strip("'")
        if not 元.get('name') or not 元.get('description'):
            raise RuntimeError('feishu: '+入口+' needs a skill name and a description')
        自身.名='feishu'
        自身.正文=原始[匹配.end():].strip()
        自身.候选={
            'path':入口,'name':元['name'],'description':元['description'],
            'invocation':{'modelInvocable':True,'userInvocable':True},
            'provider':自身.名,'source':'bundled','rank':0,'locator':入口,
            'resourceBase':{'kind':'opaque','description':资源说明},
        }

    def 列出(自身,选项=None):
        return [自身.候选]

    def 获取(自身,候选,选项=None):
        摘要={键:自身.候选[键] for 键 in 自身.候选 if 键 not in ('rank','locator')}
        摘要['content']=自身.正文
        return 摘要
