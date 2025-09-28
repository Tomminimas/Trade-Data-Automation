#!/usr/bin/env python3
"""Performance benchmark script for Trade Data Automation System."""

import asyncio
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List

import pandas as pd
import requests
from faker import Faker

from app.etl.pipeline import trade_data_etl_pipeline


class BenchmarkSuite:
    """Benchmark suite for testing system performance."""
    
    def __init__(self):
        self.fake = Faker()
        self.results = {}
        
    def generate_sample_data(self, num_records: int) -> List[Dict]:
        """Generate sample trade data for benchmarking."""
        symbols = ['AAPL', 'MSFT', 'GOOGL', 'TSLA', 'AMZN', 'META', 'NVDA', 'NFLX', 'AMD', 'INTC']
        sides = ['BUY', 'SELL']
        brokers = ['IBKR', 'SCHWAB', 'FIDELITY', 'ETRADE', 'TD_AMERITRADE']
        
        trades = []
        base_time = datetime.now() - timedelta(days=30)
        
        for i in range(num_records):
            trade = {
                'execution_ts': (base_time + timedelta(minutes=i)).isoformat() + 'Z',
                'symbol': self.fake.random_element(symbols),
                'side': self.fake.random_element(sides),
                'quantity': self.fake.random_int(min=1, max=1000),
                'price': round(self.fake.random.uniform(10, 1000), 2),
                'broker': self.fake.random_element(brokers),
                'trader': self.fake.user_name()
            }
            trades.append(trade)
        
        return trades
    
    def benchmark_api_bulk_upload(self, num_trades: int, num_requests: int = 10) -> Dict:
        """Benchmark API bulk upload performance."""
        print(f"Benchmarking API bulk upload: {num_trades} trades x {num_requests} requests")
        
        sample_data = self.generate_sample_data(num_trades)
        bulk_data = {"trades": sample_data}
        
        times = []
        success_count = 0
        
        for i in range(num_requests):
            start_time = time.time()
            
            try:
                response = requests.post(
                    "http://localhost:8000/api/v1/trades/bulk",
                    json=bulk_data,
                    timeout=30
                )
                
                end_time = time.time()
                duration = end_time - start_time
                times.append(duration)
                
                if response.status_code == 200:
                    success_count += 1
                    result = response.json()
                    print(f"Request {i+1}: {duration:.2f}s, {result['successful_trades']} successful")
                else:
                    print(f"Request {i+1}: Failed with status {response.status_code}")
                    
            except Exception as e:
                print(f"Request {i+1}: Error - {e}")
                times.append(30)  # Timeout time
        
        if times:
            avg_time = sum(times) / len(times)
            min_time = min(times)
            max_time = max(times)
            throughput = (num_trades * success_count) / sum(times) if sum(times) > 0 else 0
            
            return {
                'num_trades': num_trades,
                'num_requests': num_requests,
                'success_count': success_count,
                'success_rate': success_count / num_requests * 100,
                'avg_time_seconds': avg_time,
                'min_time_seconds': min_time,
                'max_time_seconds': max_time,
                'throughput_trades_per_second': throughput
            }
        else:
            return {'error': 'No successful requests'}
    
    def benchmark_etl_pipeline(self, num_records: int) -> Dict:
        """Benchmark ETL pipeline performance."""
        print(f"Benchmarking ETL pipeline: {num_records} records")
        
        # Create temporary CSV file
        import tempfile
        import os
        
        sample_data = self.generate_sample_data(num_records)
        df = pd.DataFrame(sample_data)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            df.to_csv(f.name, index=False)
            temp_file = f.name
        
        try:
            start_time = time.time()
            
            result = trade_data_etl_pipeline([temp_file], validate_only=True)
            
            end_time = time.time()
            duration = end_time - start_time
            
            return {
                'num_records': num_records,
                'duration_seconds': duration,
                'throughput_records_per_second': num_records / duration if duration > 0 else 0,
                'validation_result': result
            }
            
        finally:
            os.unlink(temp_file)
    
    def benchmark_database_queries(self, num_queries: int = 100) -> Dict:
        """Benchmark database query performance."""
        print(f"Benchmarking database queries: {num_queries} queries")
        
        query_times = []
        success_count = 0
        
        for i in range(num_queries):
            start_time = time.time()
            
            try:
                response = requests.get(
                    "http://localhost:8000/api/v1/trades",
                    params={'limit': 100},
                    timeout=10
                )
                
                end_time = time.time()
                duration = end_time - start_time
                query_times.append(duration)
                
                if response.status_code == 200:
                    success_count += 1
                else:
                    print(f"Query {i+1}: Failed with status {response.status_code}")
                    
            except Exception as e:
                print(f"Query {i+1}: Error - {e}")
                query_times.append(10)  # Timeout time
        
        if query_times:
            avg_time = sum(query_times) / len(query_times)
            min_time = min(query_times)
            max_time = max(query_times)
            
            return {
                'num_queries': num_queries,
                'success_count': success_count,
                'success_rate': success_count / num_queries * 100,
                'avg_time_seconds': avg_time,
                'min_time_seconds': min_time,
                'max_time_seconds': max_time,
                'queries_per_second': num_queries / sum(query_times) if sum(query_times) > 0 else 0
            }
        else:
            return {'error': 'No successful queries'}
    
    def benchmark_kpi_calculation(self, num_calculations: int = 50) -> Dict:
        """Benchmark KPI calculation performance."""
        print(f"Benchmarking KPI calculations: {num_calculations} calculations")
        
        calculation_times = []
        success_count = 0
        
        for i in range(num_calculations):
            start_time = time.time()
            
            try:
                response = requests.get(
                    "http://localhost:8000/api/v1/kpis/daily",
                    timeout=10
                )
                
                end_time = time.time()
                duration = end_time - start_time
                calculation_times.append(duration)
                
                if response.status_code == 200:
                    success_count += 1
                else:
                    print(f"Calculation {i+1}: Failed with status {response.status_code}")
                    
            except Exception as e:
                print(f"Calculation {i+1}: Error - {e}")
                calculation_times.append(10)  # Timeout time
        
        if calculation_times:
            avg_time = sum(calculation_times) / len(calculation_times)
            min_time = min(calculation_times)
            max_time = max(calculation_times)
            
            return {
                'num_calculations': num_calculations,
                'success_count': success_count,
                'success_rate': success_count / num_calculations * 100,
                'avg_time_seconds': avg_time,
                'min_time_seconds': min_time,
                'max_time_seconds': max_time,
                'calculations_per_second': num_calculations / sum(calculation_times) if sum(calculation_times) > 0 else 0
            }
        else:
            return {'error': 'No successful calculations'}
    
    def run_full_benchmark(self) -> Dict:
        """Run the complete benchmark suite."""
        print("Starting Trade Data Automation System Benchmark")
        print("=" * 50)
        
        results = {
            'timestamp': datetime.now().isoformat(),
            'benchmarks': {}
        }
        
        # API Bulk Upload Benchmarks
        print("\n1. API Bulk Upload Benchmarks")
        print("-" * 30)
        
        for num_trades in [10, 100, 1000]:
            results['benchmarks'][f'api_bulk_upload_{num_trades}'] = self.benchmark_api_bulk_upload(num_trades, 5)
        
        # ETL Pipeline Benchmarks
        print("\n2. ETL Pipeline Benchmarks")
        print("-" * 30)
        
        for num_records in [100, 1000, 10000]:
            results['benchmarks'][f'etl_pipeline_{num_records}'] = self.benchmark_etl_pipeline(num_records)
        
        # Database Query Benchmarks
        print("\n3. Database Query Benchmarks")
        print("-" * 30)
        
        results['benchmarks']['database_queries'] = self.benchmark_database_queries(100)
        
        # KPI Calculation Benchmarks
        print("\n4. KPI Calculation Benchmarks")
        print("-" * 30)
        
        results['benchmarks']['kpi_calculations'] = self.benchmark_kpi_calculation(50)
        
        # Summary
        print("\n5. Benchmark Summary")
        print("-" * 30)
        
        self.print_summary(results)
        
        return results
    
    def print_summary(self, results: Dict):
        """Print benchmark summary."""
        print("\nBenchmark Results Summary:")
        print("=" * 50)
        
        # API Performance
        api_100 = results['benchmarks'].get('api_bulk_upload_100', {})
        if 'throughput_trades_per_second' in api_100:
            print(f"API Throughput (100 trades): {api_100['throughput_trades_per_second']:.2f} trades/sec")
            print(f"API Success Rate: {api_100.get('success_rate', 0):.1f}%")
        
        # ETL Performance
        etl_1000 = results['benchmarks'].get('etl_pipeline_1000', {})
        if 'throughput_records_per_second' in etl_1000:
            print(f"ETL Throughput (1000 records): {etl_1000['throughput_records_per_second']:.2f} records/sec")
        
        # Database Performance
        db_queries = results['benchmarks'].get('database_queries', {})
        if 'queries_per_second' in db_queries:
            print(f"Database Queries: {db_queries['queries_per_second']:.2f} queries/sec")
            print(f"Query Success Rate: {db_queries.get('success_rate', 0):.1f}%")
        
        # KPI Performance
        kpi_calc = results['benchmarks'].get('kpi_calculations', {})
        if 'calculations_per_second' in kpi_calc:
            print(f"KPI Calculations: {kpi_calc['calculations_per_second']:.2f} calculations/sec")
            print(f"KPI Success Rate: {kpi_calc.get('success_rate', 0):.1f}%")
        
        print("\nPerformance Targets:")
        print("- API Throughput: > 100 trades/sec")
        print("- ETL Throughput: > 1000 records/sec")
        print("- Database Queries: > 50 queries/sec")
        print("- KPI Calculations: > 10 calculations/sec")
        print("- Success Rate: > 95%")
    
    def save_results(self, results: Dict, filename: str = "benchmark-results.json"):
        """Save benchmark results to file."""
        with open(filename, 'w') as f:
            json.dump(results, f, indent=2)
        print(f"\nBenchmark results saved to {filename}")


def main():
    """Main benchmark function."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Trade Data Automation System Benchmark")
    parser.add_argument("--api-only", action="store_true", help="Run only API benchmarks")
    parser.add_argument("--etl-only", action="store_true", help="Run only ETL benchmarks")
    parser.add_argument("--db-only", action="store_true", help="Run only database benchmarks")
    parser.add_argument("--kpi-only", action="store_true", help="Run only KPI benchmarks")
    parser.add_argument("--output", default="benchmark-results.json", help="Output file for results")
    
    args = parser.parse_args()
    
    benchmark = BenchmarkSuite()
    
    if args.api_only:
        print("Running API benchmarks only...")
        results = {
            'timestamp': datetime.now().isoformat(),
            'benchmarks': {}
        }
        for num_trades in [10, 100, 1000]:
            results['benchmarks'][f'api_bulk_upload_{num_trades}'] = benchmark.benchmark_api_bulk_upload(num_trades, 5)
    elif args.etl_only:
        print("Running ETL benchmarks only...")
        results = {
            'timestamp': datetime.now().isoformat(),
            'benchmarks': {}
        }
        for num_records in [100, 1000, 10000]:
            results['benchmarks'][f'etl_pipeline_{num_records}'] = benchmark.benchmark_etl_pipeline(num_records)
    elif args.db_only:
        print("Running database benchmarks only...")
        results = {
            'timestamp': datetime.now().isoformat(),
            'benchmarks': {}
        }
        results['benchmarks']['database_queries'] = benchmark.benchmark_database_queries(100)
    elif args.kpi_only:
        print("Running KPI benchmarks only...")
        results = {
            'timestamp': datetime.now().isoformat(),
            'benchmarks': {}
        }
        results['benchmarks']['kpi_calculations'] = benchmark.benchmark_kpi_calculation(50)
    else:
        results = benchmark.run_full_benchmark()
    
    benchmark.save_results(results, args.output)


if __name__ == "__main__":
    main()

