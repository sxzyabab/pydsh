'冻结的行选择。评论、输入框引用和提交评审都用同一份'
from __future__ import annotations
__all__=['选择评审行','格式化评审评论','判断评审仍在']


def 选择评审行(文件:dict,代码侧:str,起始行:int,结束行:int)->dict|None:
    '两端都在同一个已显示的块里才冻结。跨块或未变更间隙则 None'
    范围起=起始行 if 起始行<结束行 else 结束行
    范围止=结束行 if 结束行>起始行 else 起始行
    命中块=None
    for 差异块 in 文件['hunks']:
        行起=差异块['oldStart'] if 代码侧=='L' else 差异块['newStart']
        行数=差异块['oldLines'] if 代码侧=='L' else 差异块['newLines']
        if 范围起>=行起 and 范围止<行起+行数:
            命中块=差异块
            break
    if 命中块 is None:
        return None
    旧起=命中块['oldStart']-1 if 命中块['oldLines']==0 else 命中块['oldStart']
    新起=命中块['newStart']-1 if 命中块['newLines']==0 else 命中块['newStart']
    块头文本='@@ -'+str(旧起)+','+str(命中块['oldLines'])+' +'+str(新起)+','+str(命中块['newLines'])+' @@'
    return {
        'path':文件['path'],'side':代码侧,'startLine':范围起,'endLine':范围止,'body':'',
        'hunk':块头文本+'\n'+'\n'.join(命中块['lines']),
    }


def 格式化评审评论(选择:dict,序号:int)->str:
    '写成会进入普通用户消息的引用。围栏比正文里的反引号更长'
    评论=选择['comment']
    来源=选择['source']
    if 评论['startLine']==评论['endLine']:
        范围=str(评论['startLine'])
    else:
        范围=str(评论['startLine'])+'-'+str(评论['endLine'])
    最长=3
    文本=评论['hunk']
    下标=0
    while 下标<len(文本):
        if 文本[下标]=='`':
            长度=0
            while 下标<len(文本) and 文本[下标]=='`':
                长度=长度+1
                下标=下标+1
            if 长度+1>最长:
                最长=长度+1
        else:
            下标=下标+1
    围栏='`'*最长
    if 来源['kind']=='local':
        出处='Source: Local ('+来源['scope']+')'
    else:
        出处='Source: '+来源['url']+'\nCommit: '+来源['headSha']
    return '## User Comment '+str(序号)+'\nFile: '+评论['path']+'\nSide: '+评论['side']+'\nLines: '+范围+'\n'+出处+'\nDiff hunk:\n'+围栏+'diff\n'+评论['hunk']+'\n'+围栏+'\nComment:\n'+评论['body']


def 判断评审仍在(选择:dict,来源:dict,文件:dict)->bool:
    '当前差异还含着当时抓住的范围和块'
    记录=选择['source']
    if 记录['kind']=='change' and (来源['kind']!='change' or 来源.get('headSha')!=记录.get('headSha')):
        return False
    评论=选择['comment']
    当前选择=选择评审行(文件,评论['side'],评论['startLine'],评论['endLine'])
    return 当前选择 is not None and 当前选择['hunk']==评论['hunk']
