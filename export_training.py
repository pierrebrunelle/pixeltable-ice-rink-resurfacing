"""Export the ice checks as training data (follows the Pixeltable 'Export data for ML training' recipe).

Writes a folder of Parquet files for external tools and builds a PyTorch DataLoader over the same query:

    python export_training.py rink
"""

import argparse
from pathlib import Path

import pixeltable as pxt

from app import IceChecks, TableModel


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('target', nargs='?', default='rink')
    parser.add_argument('--out', default=str(Path(__file__).parent / 'exports'))
    args = parser.parse_args()

    TableModel.bind_all(args.target)
    features = IceChecks.select(
        IceChecks.thickness_mm,
        IceChecks.surface_temp_c,
        IceChecks.skaters,
        IceChecks.local_hour,
        IceChecks.local_weekday,
        IceChecks.condition,
    )
    out = Path(args.out)
    out.mkdir(exist_ok=True)
    pxt.io.export_parquet(features, out / 'ice_checks', if_exists='replace')  # a folder of Parquet parts
    print('parquet:', sorted(p.name for p in (out / 'ice_checks').iterdir()))

    try:
        import torch  # noqa: F401
        from torch.utils.data import DataLoader
    except ImportError:
        print('torch not installed; skipping the DataLoader step')
        return
    dataset = features.to_pytorch_dataset()
    batches = list(DataLoader(dataset, batch_size=8))
    print(f'DataLoader: {len(batches)} batches; first batch keys: {sorted(batches[0].keys())}')
    print('thickness_mm batch:', batches[0]['thickness_mm'])


if __name__ == '__main__':
    main()
