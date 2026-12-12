if __package__:
    from . import rake
else:
    # A hyphenated source checkout can be collected as a top-level module.
    import rake

__all__ = ["rake"]
