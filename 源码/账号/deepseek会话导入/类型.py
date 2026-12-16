'导入结果和失败类别。线路上的类别字符串保持上游原文'
__all__=['支持的导出格式版本','失败原因','是失败原因']

支持的导出格式版本=3
失败原因=(
    'too-large',
    'unreadable-archive',
    'missing-manifest',
    'missing-index',
    'unsupported-version',
    'no-conversations',
    'workspace-not-found',
    'busy',
)

def 是失败原因(值):
    '这个字符串是不是宿主会写进结果的失败类别'
    return isinstance(值,str) and 值 in 失败原因
