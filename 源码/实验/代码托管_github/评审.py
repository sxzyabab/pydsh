'向 GitHub 提交评审。先核对提交，写出去之后不再重试'
from __future__ import annotations
lazy import re
lazy from ..代码托管 import 托管未定,托管被拒,托管失败工具

__all__=['评审工具']

已知状态=re.compile(r'\(HTTP (?:400|401|403|404|409|422)\)')
事件表={'comment':'COMMENT','approve':'APPROVE','request-changes':'REQUEST_CHANGES'}

class 评审工具:
    'GitHub 评审评论行与失败结果'
    @staticmethod
    def 行内(评论:dict)->dict:
        '把一行或一段评论收成 GitHub 要的 side 和行号。单行不带起点'
        侧='LEFT' if 评论['side']=='L' else 'RIGHT'
        结果={'path':评论['path'],'side':侧,'line':评论['endLine'],'body':评论['body']}
        if 评论['startLine']!=评论['endLine']:
            结果['start_line']=评论['startLine']
            结果['start_side']=侧
        return 结果

    @staticmethod
    def 评审失败(输出:dict,正在写:bool)->dict:
        '非零退出收成 failed。写出去之后，不认识的状态算结果不明'
        消息=输出['stderr'].strip() or 输出['stdout'].strip() or 'GitHub 请求失败'
        认识=已知状态.search(输出['stderr']) is not None
        种类=托管未定 if 正在写 and not 认识 else 托管被拒
        return 托管失败工具.成结果(种类(消息))
