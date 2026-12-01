"""Preserve exact native probe rows on an absolute clock across restarts."""
def join_native_prefix(parts):
    """parts: [(native text, lower-exclusive or None, upper-inclusive), ...]."""
    result=[];previous=None
    for index,(text,lower,upper) in enumerate(parts):
        found_upper=False
        for line in text.splitlines(keepends=True):
            if line.lstrip().startswith('#'):
                if index==0:result.append(line)
                continue
            if not line.strip():continue
            t=float(line.split()[0])
            if (lower is None or t>lower) and t<=upper:
                if previous is not None and t<=previous:raise ValueError('nonmonotonic_native_restart_prefix')
                if previous is None and t!=0:raise ValueError('native_restart_prefix_missing_zero')
                result.append(line if line.endswith('\n') else line+'\n');previous=t
                found_upper|=t==upper
        if not found_upper:raise ValueError('native_restart_prefix_missing_exact_checkpoint')
    return ''.join(result)
