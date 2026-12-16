class 工作区变更错误(Exception):
    '工作区变更失败的基类'

class 记录器错误(工作区变更错误,ValueError):
    '轮次记录的内容来源对不上约定'

class 版本库错误(工作区变更错误,OSError):
    'git 命令失败、超时，或输出越界'

class 捕获错误(工作区变更错误,OSError):
    '捕获读写失败'

class 行数统计错误(工作区变更错误,ValueError):
    '行数统计输出畸形'
