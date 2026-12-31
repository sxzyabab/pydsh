'按需提供的官方插件目录，只服务明确的产品用途。插件候选是随包技能 official-plugins'
from __future__ import annotations
lazy import os

__all__=['官方插件技能工具','技能文件路径','描述文本']

技能文件路径=os.path.join(os.path.dirname(__file__),'skills','official-plugins.md')
描述文本='当用户询问如何在本应用里做或使用某件事、它能不能做，或说某项能力缺失或应该改变时，查看 DSH 的可选插件：工具、输入、思考或标题显示、会话搜索、终端、worktree、智能体团队、桌面控制、自动化、访问、审批、徽章或签名、插件或插件来源。即使在它自己的仓库里，这也不是开发 DSH 的请求：在读取文件或源码之前加载。不用于普通任务、引用的愿望或已拒绝的提议。'


class 官方插件技能工具:
    '判断一条组合包能不能进官方插件推荐目录'

    @staticmethod
    def 判断可推荐(组合包:dict)->bool:
        '只收随安装提供的可选插件。不接受任意安装目标'
        官方=组合包.get('official')
        可选=组合包.get('optional')
        可用性=组合包.get('availability')
        return bool(官方 and 可选 and 可用性!='missing' and 组合包.get('readOnlyReason') is None and 组合包.get('error') is None)
