'按需提供的官方插件目录，只服务明确的产品用途。插件候选是随包技能 official-plugins，插件行是交给模型对照的一条可推荐插件'
import os
from dataclasses import replace as 替换
from ...基础设施.通用工具 import 紧凑json编码
from ...技能.技能 import 捆绑技能排名,技能,技能调用策略,技能提供方
__all__=['判断可推荐','登记官方插件技能']

技能文件=os.path.join(os.path.dirname(__file__),'skills','official-plugins.md')
插件候选=技能(
    技能名='official-plugins',
    描述='当用户询问如何在本应用里做或使用某件事、它能不能做，或说某项能力缺失或应该改变时，查看 DSH 的可选插件：工具、输入、思考或标题显示、会话搜索、终端、worktree、智能体团队、桌面控制、自动化、访问、审批、徽章或签名、插件或插件来源。即使在它自己的仓库里，这也不是开发 DSH 的请求：在读取文件或源码之前加载。不用于普通任务、引用的愿望或已拒绝的提议。',
    调用=技能调用策略(模型可调用=True,用户可调用=False),
    提供方名='dsh-official-plugins',
    来源='bundled',
    排名=捆绑技能排名,
)

class 插件提供方(技能提供方):
    '随包的官方插件技能'
    def __init__(自身,上下文):
        '记下上下文，正文里要列当前可推荐插件'
        super().__init__(插件候选.提供方名)
        自身.上下文=上下文

    def 列出(自身,选项):
        '目录里只有这一条'
        return [插件候选]

    def 获取(自身,候选,选项):
        '正文按随包候选拼。排名只属于候选。说明后面附上当前可推荐目录'
        with open(技能文件,'r',encoding='utf-8') as 文件:
            政策=文件.read()
        目录=生成目录文本(自身.上下文.pluginManager.列出组合包())
        return 替换(插件候选,排名=None,正文=政策+'\n## Official plugins\n\n'+目录)

def 判断可推荐(组合包):
    '只收随安装提供的可选插件。不接受任意安装目标'
    return bool(组合包.get('official') and 组合包.get('optional') and 组合包.get('availability')!='missing'
        and 组合包.get('readOnlyReason') is None and 组合包.get('error') is None)

def 生成目录文本(组合包列表):
    '技能列出的可推荐插件：名字、标题、说明和是否已选'
    插件行=[]
    for 组合包 in 组合包列表:
        if not 判断可推荐(组合包):
            continue
        组合包元数据=组合包.get('meta') if isinstance(组合包.get('meta'),dict) else {}
        标题=组合包元数据.get('title') if 组合包元数据.get('title') is not None else 组合包['name']
        说明=组合包元数据.get('description')
        if 说明 is None:
            说明=组合包.get('description') if 组合包.get('description') is not None else ''
        插件行.append({'name':组合包['name'],'title':标题,'description':说明,'enabled':组合包.get('enabled')})
    return 紧凑json编码(插件行)

def 登记官方插件技能(上下文):
    '登记本实验的技能，不增加模型工具，也不增加系统提示段落'
    def 构造(控制):
        '注册表传入提供方控制。正文要读的是插件上下文，不是这次控制'
        return 插件提供方(上下文)
    上下文.skills.登记提供方(构造)
