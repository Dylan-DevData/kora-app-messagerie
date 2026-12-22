"use client";

import { useEffect, useRef } from "react";
import L from "leaflet";

export type LocationMapPerson = {
  username: string;
  display_name: string;
  distance_km: number;
  latitude: number;
  longitude: number;
};

type LocationMapProps = {
  center: [number, number];
  people: LocationMapPerson[];
};

const tileUrl = process.env.NEXT_PUBLIC_MAP_TILE_URL || "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
const attribution = process.env.NEXT_PUBLIC_MAP_ATTRIBUTION || '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>';

export default function LocationMap({ center, people }: LocationMapProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [latitude, longitude] = center;

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;
    const currentCenter: [number, number] = [latitude, longitude];
    const map = L.map(container, { scrollWheelZoom: false }).setView(currentCenter, 13);
    L.tileLayer(tileUrl, { attribution, maxZoom: 19, minZoom: 3 }).addTo(map);
    L.circleMarker(currentCenter, {
      radius: 9,
      color: "#081326",
      weight: 3,
      fillColor: "#f17926",
      fillOpacity: 1,
    }).addTo(map).bindPopup("Votre position approximative");
    for (const person of people) {
      L.circleMarker([person.latitude, person.longitude], {
        radius: 8,
        color: "#081326",
        weight: 2,
        fillColor: "#69d9d0",
        fillOpacity: 1,
      }).addTo(map).bindPopup(`${person.display_name} · environ ${person.distance_km} km`);
    }
    return () => { map.remove(); };
  }, [latitude, longitude, people]);

  return <div ref={containerRef} className="location-map-canvas" role="application" aria-label="Carte des positions approximatives partagées" />;
}
