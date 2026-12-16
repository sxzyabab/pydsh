'会话控制器文件引用适配器'
from ....依赖.cordis import 服务

__all__=['会话文件引用']

class 会话文件引用(服务):
    '在已解析智能体上列出文件引用候选'
    依赖=['fileReferences']

    def __init__(自身,上下文):
        '登记 sessionFileReferences 服务'
        super().__init__(上下文,'sessionFileReferences')

    def list(自身,智能体,查询,信号):
        '委托给已组合的 fileReferences 提供方'
        return 自身.ctx.fileReferences.列举候选(智能体,查询,None)
