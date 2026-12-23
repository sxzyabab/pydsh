'已采纳布局里打开了哪些签，不把正文挂出来'
from __future__ import annotations

__all__=['侧栏标签清单']


class 侧栏标签清单:
    '成员关系从各会话布局摊平。布局存储仍是权威'

    def __init__(自身):
        '先空着。表面落到清单时再填'
        自身.行=()
        自身.会话表={}

    def 读(自身)->tuple:
        '摊平后的成员'
        return 自身.行

    def 更新(自身,会话标识:str,标签表:list):
        '用窗口里这份布局替换成员'
        行=[]
        for 签 in 标签表:
            行.append({
                'sessionId':会话标识,
                'tabId':签['id'],
                'kind':签['kind'],
                'contentId':签['contentId'],
            })
        自身.会话表[会话标识]=tuple(行)
        自身._摊平()

    def 移除(自身,会话标识:str):
        '忘掉这个被清掉的作用域'
        if 会话标识 in 自身.会话表:
            del 自身.会话表[会话标识]
        自身._摊平()

    def _摊平(自身):
        '各会话的行接成一份元组'
        行=[]
        for 批 in 自身.会话表.values():
            行.extend(批)
        自身.行=tuple(行)
