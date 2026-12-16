'临时审阅预览的地址形态。这种地址不进已记录历史'
import re

__all__=['是否审阅预览地址']

审阅地址正则=re.compile(r'^dsh-resource://plan-review/[^/?#]+/[^/?#]+$')#会话标识与审阅键两段


def 是否审阅预览地址(地址):
    '是不是临时审阅预览地址'
    return 审阅地址正则.match(地址) is not None
