"""A service that calendar_dates.txt takes off most of its weekdays is not a weekday service (network.parse_gtfs): the ATI lists a holiday service of
route 1 for weekdays in calendar.txt and then removes it on every weekday that is not a holiday."""
import io
import sys
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import network  # noqa: E402

SERVICE = {"start_date": "20260907", "end_date": "20261002"}   # four Wednesdays: September 9, 16, 23 and 30


def feed(dates):
    files = {
        "agency.txt": "agency_id,agency_name,agency_url,agency_timezone\n1,Test,https://example.org,America/Puerto_Rico\n",
        "routes.txt": "route_id,agency_id,route_short_name,route_long_name,route_type\n1,1,1,One,3\n",
        "stops.txt": "stop_id,stop_name,stop_lat,stop_lon\na,A,18.40,-66.05\nb,B,18.41,-66.06\n",
        "calendar.txt": "service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\n"
                        "week,1,1,1,1,1,0,0,20260907,20261002\nholiday,1,1,1,1,1,0,0,20260907,20261002\n",
        "calendar_dates.txt": "service_id,date,exception_type\n" + "".join(f"holiday,{d},2\n" for d in dates) + "week,20260909,2\n",
        "trips.txt": "route_id,service_id,trip_id\n1,week,t1\n1,week,t2\n1,holiday,h1\n",
        "stop_times.txt": "trip_id,arrival_time,departure_time,stop_id,stop_sequence\n"
                          + "".join(f"{t},{h}:00:00,{h}:00:00,a,1\n{t},{h}:20:00,{h}:20:00,b,2\n" for t, h in (("t1", "08"), ("t2", "09"), ("h1", "10"))),
    }
    raw = io.BytesIO()
    with zipfile.ZipFile(raw, "w") as z:
        for n, text in files.items():
            z.writestr(n, text)
    return raw.getvalue()


class CalendarDates(unittest.TestCase):
    def test_mostly_removed(self):
        self.assertTrue(network.mostly_removed(SERVICE, "wednesday", {"20260916", "20260923", "20260930"}))
        self.assertFalse(network.mostly_removed(SERVICE, "wednesday", {"20260916", "20260923"}), "half of the dates is not most of them")
        self.assertFalse(network.mostly_removed(SERVICE, "wednesday", {"20260907", "20260908", "20260910"}), "other weekdays do not count")
        self.assertFalse(network.mostly_removed({"start_date": "", "end_date": ""}, "wednesday", {"20260916"}))

    def test_a_holiday_service_is_not_a_weekday_service(self):
        off = network.parse_gtfs(feed(["20260909", "20260916", "20260923"]), "x", "X")
        on = network.parse_gtfs(feed(["20260909"]), "x", "X")
        self.assertEqual([off[3]["trips_weekday"], on[3]["trips_weekday"]], [2, 3])
        self.assertEqual(off[1][0]["properties"]["trips_weekday"], 2)


if __name__ == "__main__":
    unittest.main()
