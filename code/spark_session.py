from pyspark.sql import SparkSession


def create_spark_session():
    spark = (
        SparkSession.builder
            .appName("Enterprise Spark Series - Part 1")
            .master("local[*]")
            .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")
    return spark

if __name__ == "__main__":
    spark = create_spark_session()
    print(spark)
    spark.stop()