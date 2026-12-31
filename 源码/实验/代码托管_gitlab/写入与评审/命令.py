'把 glab 命令绑到会话上的合并请求选择规则'
from __future__ import annotations
lazy import re
lazy from urllib.parse import unquote

__all__=['glab命令规则','命令选择工具']

合并请求网址=re.compile(r'^(https?://[^\s/]+/(?:[^\s/]+/)+-/merge_requests/[1-9]\d*)(?:[/?#].*)?$')
项目网址=re.compile(r'^(https?://[a-z\d.-]+(?::\d+)?)\/((?:[\w.-]+\/)+[\w.-]+?)(?:\.git)?\/?$',re.I)
点段=re.compile(r'\/(?:\.{1,2}|-)(?:\/|$)')
接口合并请求=re.compile(
    r'^(?:https?://([^/\s?#]+)/api/v4/|\/?(?:api/v4/)?)'
    r'projects/([^/?#\s]+)/merge_requests/([1-9]\d*)(?:[/?#].*)?$'
)
项目路径=re.compile(r'^[\w.-]+(?:/[\w.-]+)+$')
宿主规则=re.compile(r'^[a-z\d.-]+(?::\d+)?$',re.I)
当前项目={':fullpath',':id'}


class 命令选择工具:
    '从 glab 命令参数选出要绑定的合并请求'

    @staticmethod
    def 查找参数(编号:str,仓库:str|None=None)->list:
        'glab mr view 打出 web_url 的参数表'
        参数=['glab','mr','view',编号]
        if 仓库 is not None:
            参数.extend(['--repo',仓库])
        参数.extend(['--output','json','--jq','.web_url'])
        return 参数

    @staticmethod
    def 选择(命令:dict)->dict|None:
        '按命令种类选出绑定'
        if 命令.get('kind')=='api-request':
            操作数=命令.get('operands') or []
            取值=命令.get('values') or []
            if len(操作数)!=1:
                return None
            匹配=接口合并请求.match(操作数[0])
            if 匹配 is None:
                return None
            网址宿主,编码,编号=匹配.group(1),匹配.group(2),匹配.group(3)
            if not re.fullmatch(r'[1-9]\d*',编号):
                return None
            if 编码 in 当前项目:
                return {'lookup':命令选择工具.查找参数(编号)}
            try:
                路径=unquote(编码)
            except Exception:
                路径=None
            if 路径 is None or 项目路径.fullmatch(路径) is None or 点段.search('/'+路径) is not None:
                return None
            宿主=网址宿主
            if 宿主 is None:
                for 选项,值 in reversed(取值):
                    if 选项=='--hostname':
                        宿主=值
                        break
            if 宿主 is None:
                return {'lookup':命令选择工具.查找参数(编号,路径)}
            if 宿主规则.fullmatch(宿主) is None:
                return None
            return {'url':'https://'+宿主+'/'+路径+'/-/merge_requests/'+编号}
        操作数=命令.get('operands') or []
        取值=命令.get('values') or []
        if len(操作数)!=1:
            return None
        选择器=操作数[0]
        网址匹配=合并请求网址.match(选择器)
        if 网址匹配 is not None:
            return {'url':网址匹配.group(1)}
        仓库=None
        for 选项,值 in reversed(取值):
            if 选项 in ('--repo','-R'):
                仓库=值
                break
        if not re.fullmatch(r'[1-9]\d*',选择器) or 仓库 is None:
            return None
        项目=项目网址.match(仓库)
        if 项目 is not None and 点段.search(仓库) is None:
            return {'url':项目.group(1)+'/'+项目.group(2)+'/-/merge_requests/'+选择器}
        return {'lookup':命令选择工具.查找参数(选择器,仓库)}


glab命令规则={
    'id':'glab',
    'version':2,
    'executable':'glab',
    'creates':[['mr','create'],['mr','new']],
    'references':{
        'subcommands':[['mr','view'],['mr','update'],['mr','checkout']],
        'valueOptions':[
            '--repo','-R','--jq','--output','-F','--page','-p','--per-page','-P','--assignee','-a','--description','-d',
            '--label','-l','--milestone','-m','--reviewer','--target-branch','--title','-t','--unlabel','-u','--branch',
            '-b','--set-upstream-to',
        ],
        'flagOptions':[
            '--comments','-c','--resolved','--system-logs','-s','--unresolved','--web','-w','--draft','--fill','-f',
            '--fill-commit-body','--lock-discussion','--ready','-r','--remove-source-branch','--squash-before-merge',
            '--unassign','--unlock-discussion','--wip','--yes','-y','--force',
        ],
    },
    'apiRequests':{
        'subcommands':[['api']],
        'valueOptions':[
            '--hostname','--method','-X','--field','-F','--raw-field','-f','--form','--header','-H','--input','--output',
        ],
        'flagOptions':['--include','-i','--paginate','--silent'],
    },
    'changeRequestPath':r'\/-\/merge_requests\/\d+',
    'urlMembers':['web_url'],
    'select':命令选择工具.选择,
}
