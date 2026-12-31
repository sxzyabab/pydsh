'面板顶行怎么描述会话所在的检出'
from __future__ import annotations
lazy from ....工具.工作区路径 import 工作区路径工具

__all__=['生成检出标签']


def 生成检出标签(状态:dict,家目录:object,翻译:object)->dict|None:
    '成功检查之后才有标签。被删掉的工作树仍显示它的分支'
    创建记录=(状态.get('worktree') or {}).get('created')
    缺失=(状态.get('worktree') or {}).get('missing')
    if 缺失 is not None and 创建记录 is not None:
        短路径=工作区路径工具.缩写家目录路径(创建记录['path'],家目录)
        return {
            'name':创建记录['branch'],'detached':False,'kind':'工作树不可用',
            'tooltip':'工作树不可用：'+短路径,'missing':True,
            'path':创建记录['path'],'worktree':True,
        }
    检出=状态.get('checkout') or {}
    if 检出.get('state')!='ready':
        return None
    事实=检出['checkout']
    短路径=工作区路径工具.缩写家目录路径(事实['root'],家目录)
    #目录就在创建的工作树里时，标出基准
    if 创建记录 is not None and 创建记录['path']==事实['root']:
        基准=创建记录['from'] if 创建记录['from'] is not None else 创建记录['baseCommit'][:7]
        return {
            'name':事实['branch'] if 事实['branch'] is not None else 事实['commit'],
            'detached':事实['branch'] is None,
            'kind':'工作树 · 基于 '+str(基准),
            'tooltip':'工作树（基于 '+str(基准)+'）：'+短路径,
            'missing':False,'path':事实['root'],'worktree':True,
        }
    #链接检出标成工作树，否则标成项目目录
    链接=事实.get('linked') is True
    return {
        'name':事实['branch'] if 事实['branch'] is not None else 事实['commit'],
        'detached':事实['branch'] is None,
        'kind':'工作树' if 链接 else '项目目录',
        'tooltip':('工作树：' if 链接 else '项目目录：')+短路径,
        'missing':False,'path':事实['root'],'worktree':链接,
    }
